"""Evaluate WordQuest Condition B against the fixed response dataset."""
import argparse
import ast
import csv
import json
import os
import statistics
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

TEST_DIR = Path(__file__).resolve().parent
MODEL = "gpt-oss-120b"
BASE_URL = "https://llm-api.arc.vt.edu/api/v1"
CONDITION_B_PROMPT = (
    "You are a smart search filter. "
    "Read the TEACHER_QUERY and decide which objects in the STUDENT_ANSWERS object array match what the teacher is asking about. "
    "Output a list of the progress_ids from the STUDENT_ANSWERS objects that match."
    "Return your answer in JSON structure following this format: {reasoning : <YOUR_MODEL_REASONING_HERE>, output : <YOUR_OUTPUT>}"
    "IMPORTANT: <YOUR_OUTPUT> must be parsable as a python list"
)

CONDITION_C_PROMPT = (
    "You are a smart search filter."
    "Read the TEACHER_QUERY and decide which objects in the STUDENT_ANSWERS object array match what the teacher is asking about."
    "STUDENT_ANSWERS contains both the question the student is answering and the student's answer to that question. " 
    "Consider the question when determining if the student's answer meets the teacher's query."
    "For each answer, decide whether it fully matches the teacher query:"
    "1. Interpret the answer by meaning, not only by matching words."
    "2. Account for synonyms and recognizable misspellings when they clearly preserve the intended meaning."
    "3. If the query requires a definition or explanation, accept only an answer that communicates that meaning."
    "4. Consider the meaning of the student's answer with respect to the context of the question"
    "5. Do not infer a match from weak, contradictory, unrelated, or incidental wording."
    "6. When the query has multiple requirements, all requirements must be satisfied. If no objects match, output an empty list."
    "7. Before producing the list, briefly verify every candidate against the rules above."
    "Output a list of the progress_ids from the STUDENT_ANSWERS objects that match."
    "Return your answer in JSON structure following this format: {reasoning : <YOUR_MODEL_REASONING_HERE>, output : <YOUR_OUTPUT>}"
    "IMPORTANT: <YOUR_OUTPUT> must be parsable as a python list"
)


def read_csv(filename):
    with (TEST_DIR / filename).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def query_llm(client, teacher_query, student_answers, condition):
    llm_prompt = ""
    if (condition == "C"):
        llm_prompt = CONDITION_C_PROMPT
    else:   # default to condition B
        llm_prompt = CONDITION_B_PROMPT
    messages = [
        {"role": "system", "content": llm_prompt},
        {"role": "user", "content": f"TEACHER_QUERY: {teacher_query}, STUDENT_ANSWERS: {student_answers}"},
    ]
    response = client.chat.completions.create(model=MODEL, messages=messages)
    output = json.loads(response.choices[0].message.content)["output"]
    if not isinstance(output, list) or any(type(item) is not int for item in output):
        raise ValueError("Expected output to be a list of integer progress IDs")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, choices=[1, 20, 40], default=1)
    parser.add_argument("--condition", type=str, choices=["B", "C"], default="B")
    args = parser.parse_args()
    responses = read_csv("test_responses.csv")
    cases = read_csv("test_set.csv")
    answers = [{"progress_id": int(row["progress_id"]),
                    "submitted_answer": row["submitted_answer"]} for row in responses]
    if (args.condition == "C"):
        answers = [{"progress_id": int(row["progress_id"]),
                            "submitted_answer": row["submitted_answer"],
                            "question_text": row["question_text"]} for row in responses]
    
    questions_and_answers = [{"progress_id": int(row["progress_id"]),
                    "submitted_answer": row["submitted_answer"],
                    "question_text": row["question_text"]} for row in responses]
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
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is missing from your environment")
    client = OpenAI(api_key=key, base_url=BASE_URL, timeout=120, max_retries=0)
    fields = ["test_id", "condition", "difficulty", "search_query", "expected_progress_ids", "actual_progress_ids", "passed", "latency_seconds", "missing_ids", "extra_ids", "error"]
    path = TEST_DIR / f"results_{args.condition}_{args.limit}.csv"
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
                actual = set(query_llm(client, case["search_query"], answers, args.condition))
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
            writer.writerow(dict(test_id=case["test_id"], condition=args.condition, difficulty=case["difficulty"], search_query=case["search_query"], expected_progress_ids=json.dumps(sorted(expected)), actual_progress_ids=json.dumps(sorted(actual)) if actual is not None else "", passed=passed, latency_seconds=round(elapsed, 4), missing_ids=json.dumps(sorted(expected - actual)) if actual is not None else "", extra_ids=json.dumps(sorted(actual - expected)) if actual is not None else "", error=error))
            file.flush()
            print(f"{case['test_id']}: {'ERROR' if error else 'PASS' if passed else 'FAIL'} ({elapsed:.2f}s)")
            if error:
                print(error)
    print(f"Accuracy: {passed_count}/{len(cases)} ({100 * passed_count / len(cases):.2f}%)")
    print(f"Errors: {error_count}")
    print(f"Median latency (valid responses): {statistics.median(latencies):.2f}s" if latencies else "Median latency: unavailable")
    print(f"Saved results to {path}")


if __name__ == "__main__":
    main()
