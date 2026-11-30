-- WordQuest synthetic free-response seed. Run on an isolated testing branch only.
-- Assumes existing student accounts and existing responses are fictional.
-- Existing attempts are preserved. Prefer students without previous attempts.
-- Questions 3 and 6 lack source text; responses are general, not passage-specific.
BEGIN;
CREATE TEMP TABLE wq_seed (exercise_id integer, response_no integer, answer text) ON COMMIT DROP;
INSERT INTO wq_seed VALUES
    (2, 1, 'A natural tendency to do something.'),
    (2, 2, 'A habit or inclination toward a particular activity.'),
    (2, 3, 'She has a proclivity for drawing whenever she is bored.'),
    (2, 4, 'Something you are naturally drawn to.'),
    (2, 5, 'It means being forced to do something.'),
    (2, 6, 'A talent that someone is born with.'),
    (2, 7, 'A strong tendancy to act a certain way.'),
    (2, 8, 'It does not mean an obligation; it means an inclination.'),
    (2, 9, 'I think it is a preference, but I am not sure.'),
    (3, 1, 'A comma separates introductory words from the main clause.'),
    (3, 2, 'I would put a comma after the introductory phrase if there is one.'),
    (3, 3, 'A comma can separate items in a list.'),
    (3, 4, 'Use a comma before a coordinating conjunction joining two independent clauses.'),
    (3, 5, 'Put a comma between every two words.'),
    (3, 6, 'A comma should always separate the subject from its verb.'),
    (3, 7, 'Commas are used to make a sentence easier to read.'),
    (3, 8, 'I need to see the sentence before deciding where the comma belongs.'),
    (3, 9, 'I would put it wherever I pause when reading.'),
    (3, 10, 'I dont know where the comma goes.'),
    (6, 1, 'Sensory details help readers imagine the surroundings.'),
    (6, 2, 'Descriptions of sounds and smells make a place feel real.'),
    (6, 3, 'Visual imagery helps the reader picture the environment.'),
    (6, 4, 'Word choice can create a gloomy or cheerful atmosphere.'),
    (6, 5, 'Imagery means the author includes photographs.'),
    (6, 6, 'The author uses descriptive language to help establish the mood.'),
    (6, 7, 'Descriptive prose tells us how the setting looks and feels.'),
    (6, 8, 'I cannot identify specific details without seeing the passage.'),
    (6, 9, 'The setting is just where the story happens.'),
    (7, 1, 'The wind whispered through the trees. The moon was a silver coin, and the lake was as smooth as glass.'),
    (7, 2, 'My backpack weighed a ton. The rain danced on the roof, and the street shone like a mirror.'),
    (7, 3, 'The classroom was a zoo. Papers flew like birds, and the clock complained all afternoon.'),
    (7, 4, 'The stars were diamonds in the sky. The night was as cold as ice, and the branches reached for me.'),
    (7, 5, 'I woke up early. I ate breakfast. I went to school.'),
    (7, 6, 'The dog ran as fast as the wind.'),
    (7, 7, 'The bees buzzed beside the bright blue blossoms. The sun smiled down on us.'),
    (7, 8, 'The thunder went boom, the clouds were mountains, and I waited a million years for the storm to end.'),
    (7, 9, 'I think a simile compares things, but I do not know how to write three devices.'),
    (26, 1, 'Something that is extremely bad or unacceptable.'),
    (26, 2, 'An action so terrible that it stands out from others.'),
    (26, 3, 'A really serious mistake that is difficult to ignore.'),
    (26, 4, 'Something that is bad.'),
    (26, 5, 'Something that is exceptionally good.'),
    (26, 6, 'A person who enjoys being around other people.'),
    (26, 7, 'It means something is reely bad and shocking.'),
    (26, 8, 'It does not just mean bad; it means shockingly bad.'),
    (26, 9, 'I think it describes something unusual, but I am not sure.'),
    (27, 1, 'A violent whirlpool.'),
    (27, 2, 'A situation full of chaos and confusion.'),
    (27, 3, 'Water spinning powerfully around a central point.'),
    (27, 4, 'A swirling mass that can pull things inward.'),
    (27, 5, 'A calm lake without any waves.'),
    (27, 6, 'A very strong rainstorm.'),
    (27, 7, 'The crowd was caught in a maelstrom of panic after the announcement.'),
    (27, 8, 'It can describe turmoil, not just moving water.'),
    (27, 9, 'I dont know, maybe a type of storm.'),
    (28, 1, 'A statement accepted as true without proof.'),
    (28, 2, 'A basic assumption used as a starting point for reasoning.'),
    (28, 3, 'A principle that is taken for granted in a mathematical system.'),
    (28, 4, 'A rule or belief that people accept as true.'),
    (28, 5, 'A theorem that must be proven first.'),
    (28, 6, 'A tool used to measure angles.'),
    (28, 7, 'A fact you dont need to prove within a system.'),
    (28, 8, 'It is not a conclusion; it is a starting assumption.'),
    (28, 9, 'I think it is a mathematical rule, but I am unsure.'),
    (28, 10, 'I have never heard of this word.'),
    (29, 1, 'A very large amount of something.'),
    (29, 2, 'An abundance or excess of something.'),
    (29, 3, 'More than enough choices or resources.'),
    (29, 4, 'The library had a plethora of books to choose from.'),
    (29, 5, 'A tiny amount of something.'),
    (29, 6, 'A shortage of supplies.'),
    (29, 7, 'It means lots and lots of stuff.'),
    (29, 8, 'Not a shortage, but an overwhelming supply.'),
    (29, 9, 'A group of people, I think.'),
    (29, 10, 'An abundunce of things.'),
    (30, 1, 'A long angry speech.'),
    (30, 2, 'An extended outburst of criticism or complaints.'),
    (30, 3, 'When someone goes on and on angrily about something.'),
    (30, 4, 'The coach launched into a tirade about the missed practice.'),
    (30, 5, 'A short friendly greeting.'),
    (30, 6, 'A calm discussion between friends.'),
    (30, 7, 'A speech, but I do not know what kind.'),
    (30, 8, 'It is an angry rant, not a polite conversation.'),
    (30, 9, 'Someone yelling and complaining for a long time.'),
    (30, 10, 'I think it means a parade.');

-- Verify every exercise has at least one eligible student.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM wq_seed s
        WHERE NOT EXISTS (
            SELECT 1 FROM "Exercise" e
            JOIN "PracticeUnit" u ON u.unit_id = e.unit_id
            JOIN "Topic" t ON t.topic_id = u.topic_id
            JOIN "Enrollment" en ON en.class_id = t.class_id
            JOIN "Student" st ON st.student_id = en.student_id
            WHERE e.exercise_id = s.exercise_id AND en.status = 'active'
              AND e.question_type = 'free response'
              AND NULLIF(TRIM(e.free_response_answer), '') IS NULL
        )
    ) THEN RAISE EXCEPTION 'Missing eligible exercise or active student; no rows inserted';
    END IF;
END $$;

WITH eligible AS (
    SELECT DISTINCT e.exercise_id, en.student_id
    FROM "Exercise" e
    JOIN "PracticeUnit" u ON u.unit_id = e.unit_id
    JOIN "Topic" t ON t.topic_id = u.topic_id
    JOIN "Enrollment" en ON en.class_id = t.class_id
    JOIN "Student" st ON st.student_id = en.student_id
    WHERE en.status = 'active' AND e.exercise_id IN (SELECT exercise_id FROM wq_seed)
), ranked AS (
    SELECT el.*, COALESCE(p.last_attempt, 0) AS last_attempt,
           ROW_NUMBER() OVER (PARTITION BY el.exercise_id ORDER BY COALESCE(p.last_attempt, 0), el.student_id) AS rn,
           COUNT(*) OVER (PARTITION BY el.exercise_id) AS n
    FROM eligible el
    LEFT JOIN LATERAL (
        SELECT MAX(sp.attempt_number) AS last_attempt
        FROM "StudentProgress" sp
        WHERE sp.exercise_id = el.exercise_id AND sp.student_id = el.student_id
    ) p ON TRUE
), assigned AS (
    SELECT s.*, r.student_id, r.last_attempt
    FROM wq_seed s JOIN ranked r ON r.exercise_id = s.exercise_id
       AND r.rn = 1 + MOD(s.response_no - 1, r.n)
    WHERE NOT EXISTS (
        SELECT 1 FROM "StudentProgress" sp
        WHERE sp.exercise_id = s.exercise_id AND sp.submitted_answer = s.answer
    )
)
INSERT INTO "StudentProgress" (student_id, exercise_id, submitted_answer, is_correct, attempt_number, answered_at, choice_id)
SELECT student_id, exercise_id, answer, FALSE,
       last_attempt + ROW_NUMBER() OVER (PARTITION BY exercise_id, student_id ORDER BY response_no),
       CURRENT_TIMESTAMP, NULL
FROM assigned
RETURNING progress_id, student_id, exercise_id, submitted_answer, attempt_number;
COMMIT;
