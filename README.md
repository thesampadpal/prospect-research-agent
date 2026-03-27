# Prospect Research Agent

A multi-agent pipeline that researches startups before sales outreach — automatically profiling the company, identifying pain points, and generating an AI pitch angle using LLM subagents.

---

## How it works

Three specialised subagents run in sequence, each making a single Groq API call:

1. **company_profile_subagent** — basic company info (what they do, funding stage, team size)
2. **pain_point_subagent** — 3 operational pain points likely faced by this type of company
3. **ai_opportunity_subagent** — the single best AI agent use case for this specific company

Each result passes through a validation hook before a final synthesis call writes a ready-to-use outreach brief.

---

## Install

```bash
pip install groq python-dotenv
```

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_api_key_here
```

Get your key at [console.groq.com](https://console.groq.com).

---

## Run

```bash
python coordinator.py <company name>
```

**Examples:**

```bash
python coordinator.py Stripe
python coordinator.py Linear
python coordinator.py "Loom AI"
```

**Example output:**

```
============================================================
  OUTREACH BRIEF: STRIPE
============================================================
## Company Snapshot
Stripe is a publicly traded fintech company providing payment
infrastructure for businesses of all sizes...

## Key Pain Points
Stripe's enterprise customers struggle with reconciling
payment data across multiple regions and currencies...

## AI Agent Pitch Angle
An AI agent that monitors failed payment patterns and
automatically triggers retry logic with personalised
recovery messaging...
============================================================
```

---

## Project structure

```
prospect-research-agent/
├── coordinator.py      # Main pipeline — orchestrates all stages
├── subagents.py        # Three LLM subagents (profile, pain points, opportunity)
├── hooks.py            # Input validation, output normalisation, prerequisite gate
├── .env                # API key (not committed)
└── .gitignore
```

---

## Concepts demonstrated

| Concept | Where |
|---|---|
| **Multi-agent orchestration** | `coordinator.py` runs three independent subagents in sequence, each with a focused system prompt and a single responsibility |
| **Tool call interception** | `interception_hook()` in `hooks.py` blocks the pipeline before any API call is made if the input is invalid |
| **PostToolUse hooks** | `normalize_output()` runs immediately after each subagent returns, validates keys, and fills missing fields with safe defaults |
| **Prerequisite gate** | `prerequisite_gate()` checks all three results contain real data before the synthesis step runs — prevents misleading output from partial data |
