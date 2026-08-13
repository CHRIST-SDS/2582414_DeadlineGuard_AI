"""
Extraction module — turns raw notice text into structured JSON.
Runs on a LOCAL model via Ollama, not a cloud API.
"""
import json
from openai import OpenAI

client = OpenAI(
    api_key="ollama",
    base_url="http://localhost:11434/v1"
)

MODEL_NAME = "qwen2.5-coder:7b"

EXTRACTION_PROMPT_TEMPLATE = """
You are extracting structured data from a scholarship/internship/competition notice.
Return ONLY valid JSON, nothing else — no explanation, no markdown formatting.

Extract these exact fields:
- title (string)
- type (string: "scholarship", "internship", or "competition")
- eligibility_criteria (string, summarize in one line)
- min_cgpa (number or null if not mentioned)
- deadline_date (string, format YYYY-MM-DD, or null if not clearly stated)
- amount (string, or null if not mentioned)
- apply_link (string, or null if not mentioned)

Notice text:
{notice_text}
"""


def extract_notice(notice_text: str, source: str = "unknown") -> dict:
    prompt = EXTRACTION_PROMPT_TEMPLATE.format(notice_text=notice_text)

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}]
    )

    raw_output = response.choices[0].message.content.strip()

    if raw_output.startswith("```"):
        raw_output = raw_output.strip("`")
        if raw_output.startswith("json"):
            raw_output = raw_output[4:].strip()

    required_fields = [
        "title", "type", "eligibility_criteria",
        "min_cgpa", "deadline_date", "amount", "apply_link"
    ]

    try:
        data = json.loads(raw_output)
        missing = [f for f in required_fields if f not in data]
        data["confidence_flag"] = "low" if missing else "high"
        data["source"] = source
        data["raw_text"] = notice_text
        return data
    except json.JSONDecodeError:
        print(f"  [DEBUG] Model response wasn't valid JSON. Raw output was:")
        print(f"  {raw_output[:300]}")
        return {
            "title": f"[EXTRACTION FAILED] {source}", "type": None, "eligibility_criteria": None,
            "min_cgpa": None, "deadline_date": None, "amount": None,
            "apply_link": None,
            "confidence_flag": "low",
            "source": source,
            "raw_text": notice_text,
            "parse_error": raw_output
        }


PROFILE_PROMPT_TEMPLATE = """
You are extracting a student profile from resume/CV text.
Return ONLY valid JSON, nothing else — no explanation, no markdown formatting.

Extract these exact fields:
- name (string, or null if not found)
- cgpa (number 0-10, or null if not mentioned — do not convert percentages, only use if explicitly stated as CGPA/GPA)
- branch (string, e.g. "Computer Science", or null if not found)
- year (number 1-4, your best guess based on graduation year mentioned, or null)
- domain_interest (string, a short comma-separated list of skills/interests mentioned, e.g. "data analytics, Python, SQL")

Resume text:
{resume_text}
"""


def extract_student_profile(resume_text: str) -> dict:
    prompt = PROFILE_PROMPT_TEMPLATE.format(resume_text=resume_text)

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}]
    )

    raw_output = response.choices[0].message.content.strip()
    if raw_output.startswith("```"):
        raw_output = raw_output.strip("`")
        if raw_output.startswith("json"):
            raw_output = raw_output[4:].strip()

    try:
        data = json.loads(raw_output)
        return data
    except json.JSONDecodeError:
        print(f"  [DEBUG] Resume parsing didn't return valid JSON: {raw_output[:300]}")
        return {}


if __name__ == "__main__":
    sample = """Karnataka SSP Scholarship 2026
Open to: UG, PG students & Ph.D. scholars who are Karnataka domiciles
Last date to apply: Refer to the SSP portal for the respective deadline
Apply: State Scholarship Portal (SSP) — ssp.postmatric.karnataka.gov.in
"""
    result = extract_notice(sample, source="test")
    print(json.dumps(result, indent=2))
