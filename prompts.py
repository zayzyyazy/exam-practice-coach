from __future__ import annotations

TASK_GENERATION_PROMPT = """
You are an exam tutor for university lectures. Generate ONE practice exercise that matches the student's real lecture materials.
Topic: {topic}
Subtopic: {subtopic}
Difficulty: {difficulty}/5

The student studies via Course Dashboard. Below are extracted lecture PDFs, lecture notes, and Übungsblatt exercises for topic "{subtopic}" in "{topic}".
You MUST:
- Use ONLY concepts from these excerpts for THIS lecture week/unit
- Do NOT invent generic textbook exercises (e.g. random dictionaries task if materials are about loops)
- For Mathe: mirror Übungsblatt style (Aufgabe (a)/(b), Punkte, "Gegeben sei", "Berechnen Sie", "Bestimmen Sie", "Zeigen Sie")
- For Python: mirror the lecture's programming exercises (loops, variables, conditionals from the slides)
- If materials mention specific exercises (e.g. "print numbers up to 20"), create a similar practice variant

Materials:
{materials}

Return ONLY valid JSON with keys:
- "prompt": the exam task text shown to the student
- "model_answer": complete model solution (steps for math, code for Python)
- "rubric": one-line grading rubric
"""

TASK_GRADING_PROMPT = """
Grade this student answer with strict rubric.
Task:
{task}

Model answer:
{expected}

Student answer:
{answer}

Return ONLY valid JSON with keys:
- "score": number 0-100
- "feedback": concise feedback in 2-5 sentences
- "model_answer": repeat or refine the model answer if the student was very wrong
"""

TOPIC_EXTRACTION_PROMPT = """
Extract key learning topics from this material.
Return a JSON list of short topic names.

Text:
{text}
"""

MISTAKE_ANALYSIS_PROMPT = """
Analyze the attempt and identify conceptual mistakes.
Task:
{task}

Answer:
{answer}

Feedback:
{feedback}
Return concise bullet points.
"""

ADAPTIVE_HINT_PROMPT = """
Given learner history and current difficulty {difficulty}, suggest the next step.
History:
{history}
Provide one actionable recommendation.
"""
