"""Evaluate WordQuest Condition A against the fixed response dataset."""
import argparse
import ast
import csv
import json
import os
import statistics
import time
from pathlib import Path

from dotenv import load_dotenv
import psycopg

TEST_DIR = Path(__file__).resolve().parent


def read_csv(filename):
    with (TEST_DIR / filename).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def query_baseline(conn, keywords, valid_ids):
    # Case-insensitive substring matching, with OR between supplied keywords.
    terms = [term.strip().lower() for term in keywords.split("|") if term.strip()]
    if not terms:
        raise ValueError("Missing baseline keywords")
    patterns = ["%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%" for term in terms]
    rows = conn.execute(
        'SELECT progress_id FROM "StudentProgress" '
        'WHERE progress_id = ANY(%s) AND LOWER(submitted_answer) LIKE ANY(%s)',
        (sorted(valid_ids), patterns),
    ).fetchall()
    return [row[0] for row in rows]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, choices=[1, 20, 40], default=1)
    args = parser.parse_args()
    responses = read_csv("test_responses.csv")
    cases = read_csv("test_set.csv")
    answers = [{"progress_id": int(row["progress_id"]),
                "submitted_answer": row["submitted_answer"]} for row in responses]
    valid_ids = {row["progress_id"] for row in answers}
    if len(answers) != 90 or len(valid_ids) != 90 or len(cases) != 40:
        raise ValueError("Expected 90 unique responses and 40 test cases")
    for case in cases:
        expected = ast.literal_eval(case["expected_progress_ids"])
        if not isinstance(expected, list) or not set(expected) <= valid_ids or len(set(expected)) != int(case["expected_count"]):
            raise ValueError(f"Invalid answer key for {case['test_id']}")
    if args.limit == 20:
        # Balanced preliminary subset: 6 easy, 8 medium, 6 difficult.
        cases = [case for difficulty, count in [("easy", 6), ("medium", 8), ("difficult", 6)]
                 for case in [row for row in cases if row["difficulty"].lower() == difficulty][:count]]
        if len(cases) != 20:
            raise ValueError("Could not select 20 balanced cases")
    else:
        cases = cases[:args.limit]
    load_dotenv(TEST_DIR.parent / ".env")
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is missing from your environment")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
        live = dict(conn.execute(
            'SELECT progress_id, submitted_answer FROM "StudentProgress" WHERE progress_id = ANY(%s)',
            (sorted(valid_ids),),
        ).fetchall())
        snapshot = {row["progress_id"]: row["submitted_answer"] for row in answers}
        if live != snapshot:
            raise ValueError("Database responses differ from test_responses.csv; check DATABASE_URL and dataset")
        run_cases(conn, cases, valid_ids, args.limit)


def run_cases(conn, cases, valid_ids, limit):
    fields = ["test_id", "condition", "difficulty", "search_query", "expected_progress_ids", "actual_progress_ids", "passed", "latency_seconds", "missing_ids", "extra_ids", "error"]
    path = TEST_DIR / f"results_A_{limit}.csv"
    passed_count = 0
    error_count = 0
    latencies = []
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for case in cases:
            expected = set(ast.literal_eval(case["expected_progress_ids"]))
            actual = None
            error = ""
            start = time.perf_counter()
            try:
                actual = set(query_baseline(conn, case["baseline_keywords"], valid_ids))
                if not actual <= valid_ids:
                    error = "Unknown progress IDs returned"
            except Exception as exc:
                error = type(exc).__name__ + ": " + str(exc)
            elapsed = time.perf_counter() - start
            passed = not error and actual == expected
            passed_count += int(passed)
            error_count += bool(error)
            if not error:
                latencies.append(elapsed)
            writer.writerow(dict(test_id=case["test_id"], condition="A", difficulty=case["difficulty"], search_query=case["search_query"], expected_progress_ids=json.dumps(sorted(expected)), actual_progress_ids=json.dumps(sorted(actual)) if actual is not None else "", passed=passed, latency_seconds=round(elapsed, 4), missing_ids=json.dumps(sorted(expected - actual)) if actual is not None else "", extra_ids=json.dumps(sorted(actual - expected)) if actual is not None else "", error=error))
            file.flush()
            print(f"{case['test_id']}: {'ERROR' if error else 'PASS' if passed else 'FAIL'} ({elapsed:.2f}s)")
            if error:
                print(error)
                # A failed SQL statement aborts the read-only transaction.
                raise RuntimeError("Baseline query failed; results are incomplete")
    print(f"Accuracy: {passed_count}/{len(cases)} ({100 * passed_count / len(cases):.2f}%)")
    print(f"Errors: {error_count}")
    print(f"Median latency (valid responses): {statistics.median(latencies):.2f}s" if latencies else "Median latency: unavailable")
    print(f"Saved results to {path}")


if __name__ == "__main__":
    main()
