import argparse
import json
from pathlib import Path

from .config import make_rag

CASES = Path(__file__).resolve().parent.parent / "data" / "eval.json"


def main():
    parser = argparse.ArgumentParser(description="Aron Knowledge Base demo")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="Replace only the configured demo collection")
    ask = sub.add_parser("ask", help="Ask a question")
    ask.add_argument("question")
    ask.add_argument("--k", type=int, default=3)
    sub.add_parser("eval", help="Run the small labeled sample evaluation")
    args = parser.parse_args()
    rag = make_rag(seed=args.command == "seed")
    if args.command == "seed":
        print(json.dumps({"status": "seeded", "backend": rag.backend}))
    elif args.command == "ask":
        print(json.dumps(rag.ask(args.question, args.k), ensure_ascii=False, indent=2))
    else:
        cases = json.loads(CASES.read_text(encoding="utf-8"))
        results = []
        for case in cases:
            result = rag.ask(case["question"])
            expected = case["expected"]
            found = [source["chunk_id"].split(":")[0] for source in result["sources"]]
            passed = (result["abstained"] if expected is None else
                      not result["abstained"] and expected in found)
            results.append({"question": case["question"], "expected": expected,
                            "retrieved": found, "abstained": result["abstained"], "pass": passed})
        passed = sum(case["pass"] for case in results)
        print(json.dumps({"backend": rag.backend, "mode": rag.mode,
                          "passed": passed, "total": len(cases), "cases": results},
                         ensure_ascii=False, indent=2))
        if passed != len(cases):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
