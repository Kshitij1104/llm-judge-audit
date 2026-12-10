"""LLM access: provider adapter, SQLite cache, rate limiter, retries."""
import hashlib, json, os, random, sqlite3, threading, time
import urllib.error, urllib.request


class TokenBucket:
    """Thread-safe rate limiter. O(1) time and memory per request."""

    def __init__(self, rpm, clock=time.monotonic, sleep=time.sleep):
        self.rate, self.tokens = rpm / 60.0, 1.0
        self.clock, self.sleep = clock, sleep
        self.last, self.lock = clock(), threading.Lock()

    def acquire(self):
        while True:
            with self.lock:
                now = self.clock()
                self.tokens = min(1.0, self.tokens + (now - self.last) * self.rate)
                self.last = now
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
                wait = (1 - self.tokens) / self.rate
            self.sleep(wait)  # sleep outside the lock


class Cache:
    """Content-addressed cache: SHA-256(request) -> response. Makes reruns free."""

    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS c (k TEXT PRIMARY KEY, v TEXT)")
        self.lock = threading.Lock()

    @staticmethod
    def key(obj):
        return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

    def get(self, k):
        with self.lock:
            row = self.db.execute("SELECT v FROM c WHERE k=?", (k,)).fetchone()
        return row[0] if row else None

    def put(self, k, v):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO c VALUES (?,?)", (k, v))

    def close(self):
        self.db.close()


def http_transport(provider, body):
    headers = {"Content-Type": "application/json", "User-Agent": "llm-judge-audit/1.0"}
    env = provider.get("api_key_env")
    if env:
        if not os.environ.get(env):
            raise RuntimeError(f"Set the environment variable {env}")
        headers["Authorization"] = f"Bearer {os.environ[env]}"
    req = urllib.request.Request(provider["base_url"] + "/chat/completions",
                                 json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"] or ""


def mock_transport(provider, body):
    """Offline fake for testing the plumbing. Its outputs mean nothing."""
    prompt = "\n".join(m["content"] for m in body["messages"])
    h = int(hashlib.sha256((body["model"] + prompt).encode()).hexdigest(), 16)
    if "<answer_a>" in prompt:
        options = ["A", "B"] if "You must choose a winner" in prompt else ["A", "B", "A", "tie"]
        return json.dumps({"reason": "mock reason", "winner": options[h % len(options)]})
    return f"Mock answer from {body['model']} #{h % 1000}"


class BadOutput(RuntimeError):
    """The model answered, but the answer failed validation."""


class Client:
    def __init__(self, config, cache, transport=http_transport, retries=5, sleep=time.sleep):
        self.config, self.cache, self.transport = config, cache, transport
        self.retries, self.sleep = retries, sleep
        self.buckets = {a: TokenBucket(m["rpm"]) for a, m in config["models"].items()}

    def chat(self, alias, messages, parse=lambda s: s, salt=""):
        """Return parse(response). Only responses that parse are cached."""
        m = self.config["models"][alias]
        provider = self.config["providers"].get(m["provider"], {})
        body = {"model": m["name"], "messages": messages, "temperature": 0,
                "max_tokens": m["max_tokens"], **m.get("extra", {})}
        key = Cache.key({"body": body, "url": provider.get("base_url"), "salt": salt})
        hit = self.cache.get(key)
        if hit is not None:
            return parse(hit)
        error = None
        for attempt in range(self.retries):
            self.buckets[alias].acquire()
            retry_after = None
            try:
                text = self.transport(provider, body)
                if not text.strip():
                    raise ValueError("empty response (try a larger max_tokens)")
            except urllib.error.HTTPError as e:
                if e.code not in (408, 429) and e.code < 500:
                    raise RuntimeError(f"HTTP {e.code}: {e.read()[:300]!r}") from e
                error, retry_after = e, e.headers.get("Retry-After")
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                error = e
            else:
                try:
                    result = parse(text)
                except ValueError as e:
                    # At temperature 0 the same request gives the same bad output,
                    # so resending is wasted quota. Let the caller change the request.
                    raise BadOutput(f"{alias}: {e}") from e
                self.cache.put(key, text)
                return result
            if attempt + 1 < self.retries:
                try:
                    delay = float(retry_after)
                except (TypeError, ValueError):
                    delay = min(60, 2 ** attempt) + random.random()  # backoff + jitter
                if delay > 300:
                    break  # likely a daily quota: stop, resume later from cache
                self.sleep(delay)
        raise RuntimeError(f"{alias}: giving up: {error}")
