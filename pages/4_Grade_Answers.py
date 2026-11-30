"""Teacher grades free-response answers (Update)."""
import streamlit as st

from db import query, execute, friendly_error
from auth import require_role

from openai import OpenAI
import json, os

st.set_page_config(page_title="Grade Answers", page_icon="✅")
st.title("✅ Grade Answers")
account = require_role("teacher")

openai_api_key = os.getenv("OPENAI_API_KEY")
openai_api_base = "https://llm-api.arc.vt.edu/api/v1"

client = OpenAI(
    api_key=openai_api_key,
    base_url=openai_api_base,
)

def query_llm(teacher_query, student_answers):
    messages = [
        {"role": "system", "content": "You are a smart search filter. "
        "Read the TEACHER_QUERY and decide which objects in the STUDENT_ANSWERS object array match what the teacher is asking about. "
        "Output a list of the progress_ids from the STUDENT_ANSWERS objects that match."
        "Return your answer in JSON structure following this format: {reasoning : <YOUR_MODEL_REASONING_HERE>, output : <YOUR_OUTPUT>}"
        "IMPORTANT: <YOUR_OUTPUT> must be parsable as a python list"},
        {"role": "user", "content": f"TEACHER_QUERY: {teacher_query}, STUDENT_ANSWERS: {student_answers}"}
    ]

    response = client.chat.completions.create(
        model="gpt-oss-120b",
        messages=messages,
    )
    print(f"RESPONSE: {response}")
    try:
        json_output = json.loads(response.choices[0].message.content)
        print(f"JSON OUTPUT: {json_output}")
        return json_output["output"]
    except json.JSONDecodeError as e:
        return {}


# ---------------- SQL ----------------
# Add Exercise stores "free response" (with a space), but older rows may use
# "free_response". Normalizing both makes the match work either way.
FREE_RESPONSE_FILTER = (
    "REPLACE(LOWER(e.question_type), ' ', '_') = 'free_response'"
)

UNGRADED_SQL = f"""
SELECT sp.progress_id,
       s.first_name || ' ' || s.last_name AS name,
       e.question_text, sp.submitted_answer, sp.answered_at
FROM "StudentProgress" sp
JOIN "Student" s ON s.student_id = sp.student_id
JOIN "Exercise" e ON e.exercise_id = sp.exercise_id
JOIN "PracticeUnit" u ON u.unit_id = e.unit_id
JOIN "Topic" t ON t.topic_id = u.topic_id
JOIN "ClassSection" cs ON cs.class_id = t.class_id
JOIN "Enrollment" en ON en.class_id = cs.class_id AND en.student_id = sp.student_id
WHERE {FREE_RESPONSE_FILTER}
  AND cs.teacher_id = %s
  AND en.status = 'active'
ORDER BY sp.answered_at;
"""

GRADE_SQL = """
UPDATE "StudentProgress" AS sp
SET is_correct = %s
WHERE sp.progress_id = %s
  AND EXISTS (
      SELECT 1
      FROM "Exercise" e
      JOIN "PracticeUnit" u ON u.unit_id = e.unit_id
      JOIN "Topic" t ON t.topic_id = u.topic_id
      JOIN "ClassSection" cs ON cs.class_id = t.class_id
      JOIN "Enrollment" en ON en.class_id = cs.class_id
                           AND en.student_id = sp.student_id
      WHERE e.exercise_id = sp.exercise_id
        AND cs.teacher_id = %s
        AND en.status = 'active'
  );
"""

GRADED_SQL = f"""
SELECT sp.progress_id,
       s.first_name || ' ' || s.last_name AS name,
       e.question_text, sp.submitted_answer, sp.is_correct
FROM "StudentProgress" sp
JOIN "Student" s ON s.student_id = sp.student_id
JOIN "Exercise" e ON e.exercise_id = sp.exercise_id
JOIN "PracticeUnit" u ON u.unit_id = e.unit_id
JOIN "Topic" t ON t.topic_id = u.topic_id
JOIN "ClassSection" cs ON cs.class_id = t.class_id
JOIN "Enrollment" en ON en.class_id = cs.class_id AND en.student_id = sp.student_id
WHERE {FREE_RESPONSE_FILTER}
  AND cs.teacher_id = %s
  AND en.status = 'active'
ORDER BY sp.answered_at DESC
LIMIT 10;
"""

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

try:
    pending = query(UNGRADED_SQL, (account["teacher_id"],))
    graded = query(GRADED_SQL, (account["teacher_id"],))
except Exception as e:  # noqa: BLE001
    st.error(friendly_error(e))
    st.stop()

st.subheader(f"Free-response answers to review ({len(pending)})")
if not pending:
    st.info("No free-response answers to review right now.")

st.markdown("Filter student responses with a query")
input_col, icon_col = st.columns([8, 1])
llm_response = []

with input_col:
    teachers_search = st.text_input(
        "Filter student responses with a query",
        label_visibility="collapsed",
        key=f"teachers_search_{account['teacher_id']}",
    )

    if teachers_search.strip():
        # only send progress IDs and student responses to the llm
        pending_no_names = [
            {key: value for key, value in item.items()
            if key in ("progress_id", "submitted_answer")}
            for item in pending
        ]

        llm_response = query_llm(teachers_search, pending_no_names)

    # if teachers_search.strip():
    #     # remove the student's names from the data being sent to the llm for confidentiality
    #     pending_no_names = [
    #         {key: value for key, value in item.items() if key != "name"}
    #         for item in pending
    #     ]

    #     llm_response = query_llm(teachers_search, pending_no_names)

        llm_filtered = [
            item
            for item in pending 
            if item["progress_id"] in llm_response
        ]

        if not llm_filtered:
            st.info("No free response answers found that match that query.")
            # st.stop()
            pending = []

        pending = llm_filtered

with icon_col:
    st.button("ℹ️", help=f"StudentProgress IDs returned: {llm_response}")

for row in pending:
    with st.container(border=True):
        st.markdown(f"**{row['name']}** answered: _{row['question_text']}_")
        st.write(row["submitted_answer"])
        c1, c2, _ = st.columns([1, 1, 4])
        for col, label, value in ((c1, "Correct", True), (c2, "Incorrect", False)):
            if col.button(label, key=f"{label}_{row['progress_id']}"):
                try:
                    execute(
                        GRADE_SQL,
                        (value, row["progress_id"], account["teacher_id"]),
                    )
                    st.session_state["flash"] = (
                        f"Attempt #{row['progress_id']} marked {label.lower()}."
                    )
                    st.rerun()
                except Exception as e:  # noqa: BLE001
                    st.error(friendly_error(e))

st.subheader("Recent free-response results")
st.dataframe(graded, hide_index=True, use_container_width=True)
