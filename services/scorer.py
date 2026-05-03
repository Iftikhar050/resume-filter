import os
import json
import re
from groq import Groq
from dotenv import load_dotenv
from models.scoring import ResumeScore

load_dotenv()

MODEL = "llama-3.3-70b-versatile"


def get_client():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env file")
    return Groq(api_key=api_key)


SYSTEM_PROMPT = """You are an expert technical recruiter with 15 years of experience.

Your job is to evaluate a resume against a job description and return a structured JSON score.

RULES:
- Be objective and data-driven — base scores on concrete evidence in the resume
- Do NOT hallucinate skills or experience that aren't clearly stated
- red_flags should be real concerns (gaps, missing requirements, short tenures, etc.)
- strengths should be specific, not generic ("5 years of Python" not "good experience")
- summary must be exactly 2 sentences — one on fit, one on the biggest concern or strength
- Return ONLY valid JSON — no markdown fences, no preamble, no explanation

SCORING RUBRIC:
- skills_match: % of required skills from JD found in resume (0-100)
- experience_years: total years of work experience relevant to this role (integer)
- education_fit: how well education matches stated requirements (0-100)
- overall_score: weighted composite (skills 40%, experience 35%, education 25%)

OUTPUT FORMAT — return exactly this JSON structure:
{
  "skills_match": <0-100>,
  "experience_years": <integer>,
  "education_fit": <0-100>,
  "overall_score": <0-100>,
  "red_flags": ["<flag1>", "<flag2>"],
  "strengths": ["<strength1>", "<strength2>"],
  "summary": "<sentence 1>. <sentence 2>."
}"""


def build_user_prompt(resume_text: str, job_description: str) -> str:
    return f"""JOB DESCRIPTION:
{job_description.strip()}

---

RESUME:
{resume_text.strip()}

---

Score this resume against the job description. Return only the JSON object."""


def parse_score_response(raw_text: str) -> dict:
    text = raw_text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text.strip())


def validate_score(data: dict) -> dict:
    defaults = {
        "skills_match": 0,
        "experience_years": 0,
        "education_fit": 0,
        "overall_score": 0,
        "red_flags": [],
        "strengths": [],
        "summary": "No summary available.",
    }
    for key, default in defaults.items():
        if key not in data:
            data[key] = default

    for field in ("skills_match", "education_fit", "overall_score"):
        data[field] = max(0, min(100, int(data[field])))

    data["experience_years"] = max(0, int(data["experience_years"]))

    if not isinstance(data["red_flags"], list):
        data["red_flags"] = [str(data["red_flags"])]
    if not isinstance(data["strengths"], list):
        data["strengths"] = [str(data["strengths"])]

    return data


def score_resume(resume_text: str, job_description: str, candidate_name: str = None) -> ResumeScore:
    if not resume_text.strip():
        return ResumeScore(
            candidate_name=candidate_name,
            skills_match=0, experience_years=0,
            education_fit=0, overall_score=0,
            red_flags=["Resume text is empty."],
            strengths=[],
            summary="Could not score — no text was extracted.",
            scoring_success=False,
            error="Empty resume text",
        )

    if not job_description.strip():
        return ResumeScore(
            candidate_name=candidate_name,
            skills_match=0, experience_years=0,
            education_fit=0, overall_score=0,
            red_flags=[], strengths=[],
            summary="Could not score — no job description provided.",
            scoring_success=False,
            error="Empty job description",
        )

    try:
        client = get_client()
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(resume_text, job_description)},
            ],
            max_tokens=1024,
            temperature=0.1,
        )
        raw_text = response.choices[0].message.content

    except Exception as e:
        return ResumeScore(
            candidate_name=candidate_name,
            skills_match=0, experience_years=0,
            education_fit=0, overall_score=0,
            red_flags=[], strengths=[],
            summary="An unexpected API error occurred.",
            scoring_success=False,
            error=f"API error: {str(e)}",
        )

    try:
        data = parse_score_response(raw_text)
        data = validate_score(data)

        return ResumeScore(
            candidate_name=candidate_name,
            skills_match=data["skills_match"],
            experience_years=data["experience_years"],
            education_fit=data["education_fit"],
            overall_score=data["overall_score"],
            red_flags=data["red_flags"],
            strengths=data["strengths"],
            summary=data["summary"],
            scoring_success=True,
        )

    except json.JSONDecodeError as e:
        return ResumeScore(
            candidate_name=candidate_name,
            skills_match=0, experience_years=0,
            education_fit=0, overall_score=0,
            red_flags=[], strengths=[],
            summary="Failed to parse AI response.",
            scoring_success=False,
            error=f"JSON parse error: {str(e)} | Raw: {raw_text[:200]}",
        )