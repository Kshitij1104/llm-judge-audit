import argparse, copy, json
from pathlib import Path

from . import pipeline as P
from .llm import Cache, Client, http_transport, mock_transport


def main():
    ap = argparse.ArgumentParser(prog="judge_audit")
    ap.add_argument("stage", choices=["generate", "judge", "grade", "report"])
    ap.add_argument("--run", default="runs/main")
    ap.add_argument("--config", default=str(P.ROOT / "config.json"))
    ap.add_argument("--mock", action="store_true", help="offline fake models")
    args = ap.parse_args()
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    run = Path(args.run)
    run.mkdir(parents=True, exist_ok=True)
    rubric = (P.ROOT / "rubric.md").read_text(encoding="utf-8")
    # The manifest pins what produced this run.
    manifest = {"mock": args.mock, "config": config, "rubric": rubric}
    meta = run / "meta.json"
    if meta.exists():
        if json.loads(meta.read_text(encoding="utf-8")) != manifest:
            raise SystemExit("Mock mode, config or rubric changed. Use a new --run folder.")
    else:
        meta.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    live = copy.deepcopy(config)
    if args.mock:
        for m in live["models"].values():
            m["rpm"] = 1_000_000
    client = Client(live, Cache(run / "cache.db"),
                    mock_transport if args.mock else http_transport)
    if args.stage == "generate":
        P.generate(client, run, P.read_jsonl(P.ROOT / "data/questions.jsonl"))
    elif args.stage == "judge":
        P.judge_all(client, run, rubric)
    elif args.stage == "grade":
        P.grade(run, rubric, config["seed"])
    else:
        print(P.report(run, config["baseline_judge"], args.mock))


if __name__ == "__main__":
    main()
