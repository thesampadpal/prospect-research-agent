import os
import sys
import json
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

from subagents import company_profile_subagent, pain_point_subagent, ai_opportunity_subagent
from hooks import interception_hook, normalize_output, prerequisite_gate

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))


# Main research pipeline. Orchestrates the full flow: input validation → parallel subagent calls
# → output normalisation → data quality gate → final synthesis. Each stage is gated so a failure
# at any point stops the pipeline cleanly rather than producing a misleading brief.
def run_research(company_name: str) -> None:

    # --- Stage 1: Intercept bad input before wasting any API calls ---
    print(f"\n[coordinator] Starting research for: '{company_name}'")
    if not interception_hook(company_name):
        print("[coordinator] Pipeline stopped: invalid company name.")
        return

    # --- Stage 2: Run subagents one after another ---
    # Each subagent is immediately normalised after it returns so we never
    # pass raw, potentially incomplete dicts further down the pipeline.

    print("[coordinator] Running company_profile_subagent...")
    raw_profile = company_profile_subagent(company_name)
    profile = normalize_output("company_profile", raw_profile)

    print("[coordinator] Running pain_point_subagent...")
    raw_pain = pain_point_subagent(company_name)
    pain = normalize_output("pain_point", raw_pain)

    print("[coordinator] Running ai_opportunity_subagent...")
    raw_opportunity = ai_opportunity_subagent(company_name)
    opportunity = normalize_output("ai_opportunity", raw_opportunity)

    # --- Stage 3: Collect all normalised results ---
    results = {
        "company_profile": profile,
        "pain_point":      pain,
        "ai_opportunity":  opportunity,
    }

    # --- Stage 4: Gate — only synthesise if all three results contain real data ---
    if not prerequisite_gate(results):
        print("[coordinator] Pipeline blocked: incomplete research data.")
        return

    # --- Stage 5: Synthesis — pass all three results to a coordinator LLM call ---
    # The structured context is serialised to JSON so the model receives clean,
    # unambiguous data rather than a narrative summary that might drift from the facts.
    print("\n[coordinator] All gates passed. Running synthesis...\n")

    structured_context = json.dumps(results, indent=2)

    synthesis_response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a sales intelligence coordinator. You receive structured research data about a company "
                    "and write a concise outreach brief for a sales rep. "
                    "Your output must have exactly three sections with these headers:\n\n"
                    "## Company Snapshot\n"
                    "## Key Pain Points\n"
                    "## AI Agent Pitch Angle\n\n"
                    "Each section should be 2-4 sentences. Be specific, not generic. "
                    "Write as if the sales rep will read this 60 seconds before a call."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Here is the structured research data for {company_name}:\n\n"
                    f"{structured_context}\n\n"
                    "Write the outreach brief."
                ),
            },
        ],
        temperature=0.5,
    )

    brief = synthesis_response.choices[0].message.content.strip()

    # --- Stage 6: Print the final brief cleanly ---
    divider = "=" * 60
    print(divider)
    print(f"  OUTREACH BRIEF: {company_name.upper()}")
    print(divider)
    print(brief)
    print(divider)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python coordinator.py <company name>")
    else:
        company_name = " ".join(sys.argv[1:])
        run_research(company_name)
