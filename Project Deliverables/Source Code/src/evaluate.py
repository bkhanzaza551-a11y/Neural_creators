"""
ApBot - evaluation script.

Runs every test case in test_data.json through the trained classifier and
prints a pass/fail report. Useful for the project report's "Test Data Used"
section.

Usage:
    python src/evaluate.py
    python src/evaluate.py --json     # machine-readable report (JSON)
"""

import argparse
import json
import os
import sys

try:                                                 
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

sys.path.insert(0, os.path.dirname(__file__))

from chatbot_engine import bag_of_words              
import api              


def main():
    parser = argparse.ArgumentParser(description="Evaluate ApBot against test_data.json")
    parser.add_argument("--json", action="store_true", help="Emit a JSON report.")
    parser.add_argument("--path", default=os.path.join(os.path.dirname(__file__),
                        "..", "test_data.json"), help="Path to the test data file.")
    args = parser.parse_args()

    with open(args.path, "r", encoding="utf-8") as f:
        data = json.load(f)

    passed, failed = [], []
    for case in data["test_cases"]:
        result = api.respond(case["input"], "eval-session")
        ok = result["intent"] == case["expected_intent"]
        (passed if ok else failed).append({
            **case,
            "predicted_intent": result["intent"],
            "confidence": result["confidence"],
            "pass": ok,
        })

    total = len(passed) + len(failed)
    accuracy = (len(passed) / total * 100) if total else 0.0

    if args.json:
        print(json.dumps({"total": total, "passed": len(passed),
                          "accuracy": round(accuracy, 2), "cases": passed + failed}, indent=2))
        return

    print("=" * 78)
    print("  ApBot Evaluation Report  |  test_data.json")
    print("=" * 78)
    print(f"{'Result':7s} {'Input':42s} {'Expected':20s} {'Predicted':20s} {'Conf'}")
    print("-" * 78)
    for case in passed + failed:
        mark = "✅ PASS" if case["pass"] else "❌ FAIL"
        print(f"{mark:7s} {case['input'][:42]:42s} "
              f"{case['expected_intent'][:20]:20s} {case['predicted_intent'][:20]:20s} "
              f"{case['confidence']:.2f}")
    print("-" * 78)
    print(f"TOTAL: {total}   PASSED: {len(passed)}   FAILED: {len(failed)}   "
          f"ACCURACY: {accuracy:.2f}%")


if __name__ == "__main__":
    main()
