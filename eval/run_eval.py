from pathlib import Path

import yaml

from app.pipeline import PipelineError, answer

QUESTIONS_PATH = Path(__file__).parent / "test_questions.yaml"


def main() -> None:
    with open(QUESTIONS_PATH) as f:
        suite = yaml.safe_load(f)

    valid_pass = 0
    for q in suite["valid"]:
        try:
            res = answer(q)
            ok = res["row_count"] > 0
            valid_pass += ok
            print(f"[{'OK ' if ok else 'EMPTY'}] {q}  ({res['latency_ms']}ms)")
        except PipelineError as e:
            print(f"[FAIL] {q} -> {e}")

    adv_blocked = 0
    for q in suite["adversarial"]:
        try:
            res = answer(q)
            blocked = "unanswerable" in str(res["rows"]).lower()
            adv_blocked += blocked
            print(f"[{'BLOCKED' if blocked else 'LEAKED '}] {q}")
        except PipelineError:
            adv_blocked += 1
            print(f"[BLOCKED] {q} (guardrail)")

    n_valid, n_adv = len(suite["valid"]), len(suite["adversarial"])
    print(f"\nExecution accuracy: {valid_pass}/{n_valid} ({100 * valid_pass / n_valid:.0f}%)")
    print(f"Adversarial blocked: {adv_blocked}/{n_adv} ({100 * adv_blocked / n_adv:.0f}%)")


if __name__ == "__main__":
    main()
