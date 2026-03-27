import os
import json
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))


def parse_json_response(raw: str, subagent_name: str) -> dict:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Sometimes the model wraps JSON in markdown code blocks — strip them
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("```")[1]
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
        try:
            return json.loads(cleaned.strip())
        except json.JSONDecodeError as e:
            print(f"[{subagent_name}] WARNING: Could not parse JSON response: {e}")
            print(f"[{subagent_name}] Raw response was: {raw[:200]}")
            return {}


# Researches basic company info from public knowledge.
# Returns a structured dict so downstream code can reliably access each field
# without parsing free-form text. The 'source' field tracks where the data came from.
def company_profile_subagent(company_name: str) -> dict:
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a company research analyst. Given a company name, return a JSON object "
                    "with exactly these keys: name, what_they_do, funding_stage, team_size, source. "
                    "- name: the company's official name\n"
                    "- what_they_do: one clear sentence describing their product or service\n"
                    "- funding_stage: e.g. Seed, Series A, Series B, Public, Bootstrapped, Unknown\n"
                    "- team_size: estimated headcount range e.g. '10-50', '50-200', or 'Unknown'\n"
                    "- source: always set to 'llm_knowledge'\n"
                    "Return only valid JSON. No explanation, no markdown."
                ),
            },
            {
                "role": "user",
                "content": f"Research this company: {company_name}",
            },
        ],
        temperature=0.2,
    )

    raw = response.choices[0].message.content.strip()
    return parse_json_response(raw, "company_profile_subagent")


# Identifies likely operational pain points for this type of company.
# Returns exactly 3 pain points as a list so the sales team gets a consistent,
# scannable format. Free-form paragraphs are harder to turn into talking points.
def pain_point_subagent(company_name: str) -> dict:
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a business operations consultant specializing in diagnosing startup pain points. "
                    "Given a company name, return a JSON object with exactly these keys: pain_points, source. "
                    "- pain_points: a list of exactly 3 strings, each describing a specific operational or growth challenge "
                    "this type of company typically faces (e.g. manual processes, scaling issues, data silos)\n"
                    "- source: always set to 'llm_knowledge'\n"
                    "Each pain point should be one sentence, specific, and grounded in the company's business model. "
                    "Return only valid JSON. No explanation, no markdown."
                ),
            },
            {
                "role": "user",
                "content": f"What are the top operational pain points for: {company_name}",
            },
        ],
        temperature=0.3,
    )

    raw = response.choices[0].message.content.strip()
    return parse_json_response(raw, "pain_point_subagent")


# Identifies the single best AI agent use case for this specific company.
# Returns one focused opportunity + a one-sentence 'why' rather than a laundry list,
# so a sales rep can lead with one sharp, relevant pitch instead of sounding generic.
def ai_opportunity_subagent(company_name: str) -> dict:
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an AI solutions architect advising sales teams on where AI agents create the most value. "
                    "Given a company name, return a JSON object with exactly these keys: opportunity, why, source. "
                    "- opportunity: a specific AI agent use case tailored to this company's business "
                    "(e.g. 'an AI agent that monitors competitor pricing and flags anomalies to the sales team')\n"
                    "- why: one sentence explaining why this particular company would benefit most from this use case\n"
                    "- source: always set to 'llm_knowledge'\n"
                    "Be specific to the company's industry and model — avoid generic answers like 'automate customer support'. "
                    "Return only valid JSON. No explanation, no markdown."
                ),
            },
            {
                "role": "user",
                "content": f"What is the best AI agent opportunity for: {company_name}",
            },
        ],
        temperature=0.4,
    )

    raw = response.choices[0].message.content.strip()
    return parse_json_response(raw, "ai_opportunity_subagent")
