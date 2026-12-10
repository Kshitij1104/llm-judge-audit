import io, json, tempfile, unittest, urllib.error
from contextlib import redirect_stdout
from pathlib import Path

from judge_audit import metrics as M, pipeline as P
from judge_audit.llm import Cache, Client, TokenBucket, mock_transport

CFG = json.loads((P.ROOT / "config.json").read_text())
for m in CFG["models"].values():
    m["rpm"] = 1_000_000


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.cache = Cache(self.dir / "c.db")

    def tearDown(self):
        self.cache.close()
        self.tmp.cleanup()

    def client(self, transport):
        return Client(CFG, self.cache, transport, sleep=lambda s: None)

    def test_kappa_hand_computed(self):
        x, y = dict(enumerate("aabb")), dict(enumerate("aaab"))
        self.assertAlmostEqual(M.cohen_kappa(x, y), 0.5)  # po=.75, pe=.5

    def test_decided_agreement_ignores_ties(self):
        x = {1: "small", 2: "tie", 3: "large", 4: "large"}
        y = {1: "small", 2: "large", 3: "tie", 4: "small"}
        self.assertEqual(M.decided_agreement(x, y), (1, 2))

    def test_forced_choice_rejects_tie(self):
        with self.assertRaises(ValueError):
            P.parse_verdict('{"winner": "tie"}', ("A", "B"))
        self.assertEqual(P.parse_verdict('{"winner": "B"}', ("A", "B"))["winner"], "B")

    def test_consensus(self):
        got = M.consensus({1: "small", 2: "large"}, {1: "small", 2: "small"})
        self.assertEqual(got, {1: "small", 2: "tie"})

    def test_token_bucket_waits(self):
        now = [0.0]
        bucket = TokenBucket(60, lambda: now[0], lambda s: now.__setitem__(0, now[0] + s))
        bucket.acquire()
        bucket.acquire()
        self.assertAlmostEqual(now[0], 1.0)

    def test_retry_then_cache(self):
        calls = []
        def flaky(provider, body):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.URLError("down")
            return "ok"
        c = self.client(flaky)
        for _ in range(2):
            self.assertEqual(c.chat("small", [{"role": "user", "content": "x"}]), "ok")
        self.assertEqual(len(calls), 2)

    def test_bad_judge_output_rejected(self):
        for bad in ("no json", '{"winner": "C"}'):
            with self.assertRaises(ValueError):
                P.parse_verdict(bad)

    def test_position_maps_back_to_model(self):
        c = self.client(lambda p, b: '{"winner": "A", "reason": "first"}')
        pair = {"question": "q", "small": "s", "large": "l"}
        self.assertEqual(P.judge_one(c, "large", "r", pair, P.FORWARD)["winner"], "small")
        self.assertEqual(P.judge_one(c, "large", "r", pair, P.SWAPPED)["winner"], "large")

    def test_repair_retry_on_bad_output(self):
        calls = []
        def transport(provider, body):
            calls.append(body["messages"][-1]["content"])
            return "<answer_a> echoing the prompt" if len(calls) == 1 else '{"winner": "B", "reason": "x"}'
        c = self.client(transport)
        pair = {"question": "q", "small": "s", "large": "l"}
        got = P.judge_one(c, "large", "r", pair, P.FORWARD)
        self.assertEqual((got["winner"], got["repaired"], len(calls)), ("large", True, 2))

    def test_end_to_end_mock(self):
        c = self.client(mock_transport)
        with redirect_stdout(io.StringIO()):
            P.generate(c, self.dir, P.read_jsonl(P.ROOT / "data/questions.jsonl"))
            P.judge_all(c, self.dir, "rubric")
            P.grade(self.dir, "rubric", 42, ask=lambda _: "1")
        text = P.report(self.dir, "large", mock=True)
        self.assertIn("MOCK DATA", text)
        self.assertIn("/30", text)
        self.assertIn("judge is the large", text)
        self.assertIn("no-tie judge", text)
        self.assertIn("Both committed", text)
        self.assertIn("High-confidence disagreements", text)
        self.assertIn("agree with each other", text)
        self.assertIn("Natural length check", text)


if __name__ == "__main__":
    unittest.main()
