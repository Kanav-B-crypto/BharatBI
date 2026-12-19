"""Tests the assistant on 15 questions with known answers.

Run:  python -m src.ai.evaluate
Writes eval/results.csv and eval/report.md.

A question counts as correct when the AI's result contains the expected answer:
every expected column must match one of the AI's columns, with the same number of rows.
Row order, column names and extra columns are ignored. Numbers may differ by 0.5%,
or by a unit factor (crore, lakh, or a fraction shown as a percentage).
"""
import json
import time

import pandas as pd

from src.ai.assistant import Assistant
from src.database import PROJECT_ROOT

EVAL_DIR = PROJECT_ROOT / "eval"
UNIT_FACTORS = (1, 100, 0.01, 1e-5, 1e-7, 1e5, 1e7)
PAUSE_SECONDS = 5   # stay under the Gemini free tier's requests-per-minute limit


def _column_values(series: pd.Series):
    numbers = pd.to_numeric(series, errors="coerce")
    if numbers.notna().all():
        return "number", sorted(numbers.astype(float))
    return "text", sorted(str(v).strip().lower() for v in series)


def _same_values(expected, actual) -> bool:
    (kind_e, values_e), (kind_a, values_a) = expected, actual
    if kind_e != kind_a or len(values_e) != len(values_a):
        return False
    if kind_e == "text":
        return values_e == values_a
    for factor in UNIT_FACTORS:
        scaled = sorted(v * factor for v in values_e)
        if all(abs(a - e) <= 0.005 * max(abs(e), 1e-9) + 1e-6 for e, a in zip(scaled, values_a)):
            return True
    return False


def results_match(expected: pd.DataFrame, actual: pd.DataFrame) -> bool:
    if actual is None or len(expected) != len(actual):
        return False
    actual_columns = [_column_values(actual[c]) for c in actual.columns]
    return all(any(_same_values(_column_values(expected[c]), a) for a in actual_columns)
               for c in expected.columns)


def main(assistant=None, pause=PAUSE_SECONDS):
    questions = json.loads((EVAL_DIR / "questions.json").read_text(encoding="utf-8"))
    assistant = assistant or Assistant()
    records = []
    for number, item in enumerate(questions, start=1):
        expected, _ = assistant.run_query(item["expected_sql"])
        answer = assistant.ask(item["question"], explain=False)
        correct = answer.ok and results_match(expected, answer.data)
        records.append({
            "id": item["id"], "question": item["question"],
            "expected_sql": item["expected_sql"],
            "expected_result": expected.to_dict("records"),
            "ai_sql": answer.sql,
            "ai_result": answer.data.head(10).to_dict("records") if answer.ok else None,
            "executed": answer.ok, "correct": correct,
            "first_try_valid": answer.first_try_valid,
            "attempts": len(answer.attempts),
            "seconds": round(answer.seconds, 2), "error": answer.error,
        })
        print(f"[{number:>2}/{len(questions)}] {'PASS' if correct else 'FAIL'}  "
              f"{answer.seconds:5.1f}s  {item['question']}")
        if pause and number < len(questions):
            time.sleep(pause)

    df = pd.DataFrame(records)
    df.to_csv(EVAL_DIR / "results.csv", index=False)
    n = len(df)
    needed_retry = df[~df["first_try_valid"]]
    recovered = int(needed_retry["executed"].sum())
    metrics = {
        "Questions": n,
        "Answer accuracy": f"{100 * df['correct'].mean():.1f}% ({int(df['correct'].sum())}/{n})",
        "Query execution success rate": f"{100 * df['executed'].mean():.1f}%",
        "SQL validity rate (first try)": f"{100 * df['first_try_valid'].mean():.1f}%",
        "Error recovery success rate": (f"{100 * recovered / len(needed_retry):.1f}% "
                                        f"({recovered}/{len(needed_retry)})"
                                        if len(needed_retry) else "n/a (no first-try errors)"),
        "Average response time": f"{df['seconds'].mean():.1f}s",
    }
    lines = ["# AI Assistant Evaluation", "",
             f"Model: `{getattr(assistant.llm, 'model', 'unknown')}`", "",
             "| Metric | Value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in metrics.items()]
    lines += ["", "| # | Question | Result | Attempts | Time |", "|---|---|---|---|---|"]
    lines += [f"| {r.id} | {r.question} | {'✅' if r.correct else '❌'} | {r.attempts} | {r.seconds}s |"
              for r in df.itertuples()]
    (EVAL_DIR / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print()
    for key, value in metrics.items():
        print(f"{key:<32}{value}")
    print("\nSaved eval/results.csv and eval/report.md")
    return metrics


if __name__ == "__main__":
    main()
