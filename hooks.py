# Placeholder values used as defaults when a field is missing.
# Centralised here so prerequisite_gate can check against the same set.
DEFAULT_VALUE = "Unknown"
PLACEHOLDER_VALUES = {"Unknown", "unknown", "", "N/A", "n/a", "None", "none"}

# Expected keys per subagent — used by both normalize_output and prerequisite_gate.
EXPECTED_KEYS = {
    "company_profile": ["name", "what_they_do", "funding_stage", "team_size", "source"],
    "pain_point":      ["pain_points", "source"],
    "ai_opportunity":  ["opportunity", "why", "source"],
}


# PostToolUse hook — runs after any subagent returns a result.
# Validates that all expected keys exist and fills missing ones with a safe default
# so the rest of the pipeline never crashes on a KeyError. Prints a warning when
# it has to patch anything, making silent data gaps visible during development.
def normalize_output(subagent_name: str, result: dict) -> dict:
    expected = EXPECTED_KEYS.get(subagent_name)
    if expected is None:
        print(f"[normalize_output] WARNING: Unknown subagent '{subagent_name}' — skipping validation.")
        return result

    patched = []
    for key in expected:
        if key not in result:
            result[key] = DEFAULT_VALUE
            patched.append(key)
        elif isinstance(result[key], str) and not result[key].strip():
            result[key] = DEFAULT_VALUE
            patched.append(key)
        elif isinstance(result[key], list) and len(result[key]) == 0:
            result[key] = [DEFAULT_VALUE]
            patched.append(key)

    # pain_point subagent must have exactly 3 pain points — pad or trim if needed.
    if subagent_name == "pain_point" and isinstance(result.get("pain_points"), list):
        points = result["pain_points"]
        if len(points) < 3:
            shortage = 3 - len(points)
            result["pain_points"].extend([DEFAULT_VALUE] * shortage)
            patched.append(f"pain_points (padded to 3, was {len(points)})")
        elif len(points) > 3:
            result["pain_points"] = points[:3]
            patched.append(f"pain_points (trimmed to 3, was {len(points)})")

    if patched:
        print(
            f"[normalize_output] WARNING: '{subagent_name}' result was missing or empty fields — "
            f"filled with defaults: {patched}"
        )

    return result


# Pre-execution interception hook — runs BEFORE any subagent is called.
# Guards against garbage inputs that would waste an API call and return meaningless results.
# Returns True when the input looks like a real company name, False when it should be blocked.
# Prints a specific reason so the caller knows exactly why the pipeline was stopped.
def interception_hook(company_name: str) -> bool:
    BLOCKED_PLACEHOLDERS = {
        "test", "asdf", "example", "foo", "bar", "baz",
        "company", "name", "placeholder", "tbd", "n/a", "none",
    }

    if not company_name or not company_name.strip():
        print("[interception_hook] BLOCKED: company_name is empty.")
        return False

    cleaned = company_name.strip()

    if len(cleaned) < 2:
        print(f"[interception_hook] BLOCKED: '{cleaned}' is too short to be a company name (< 2 chars).")
        return False

    if cleaned.isdigit():
        print(f"[interception_hook] BLOCKED: '{cleaned}' is numeric — not a valid company name.")
        return False

    if cleaned.lower() in BLOCKED_PLACEHOLDERS:
        print(f"[interception_hook] BLOCKED: '{cleaned}' looks like a placeholder, not a real company name.")
        return False

    return True


# Prerequisite gate — runs BEFORE the synthesis step, after all three subagents have returned.
# Ensures the pipeline only synthesises a final report when all three results contain real data.
# Returns True only if every required field is non-empty and not a default placeholder value,
# so a partial or failed lookup doesn't silently produce a misleading output.
def prerequisite_gate(results: dict) -> bool:
    required_structure = {
        "company_profile": EXPECTED_KEYS["company_profile"],
        "pain_point":      EXPECTED_KEYS["pain_point"],
        "ai_opportunity":  EXPECTED_KEYS["ai_opportunity"],
    }

    all_passed = True

    for subagent_name, keys in required_structure.items():
        if subagent_name not in results:
            print(f"[prerequisite_gate] FAIL: '{subagent_name}' result is missing entirely.")
            all_passed = False
            continue

        subagent_result = results[subagent_name]

        for key in keys:
            value = subagent_result.get(key)

            if value is None:
                print(f"[prerequisite_gate] FAIL: '{subagent_name}.{key}' is missing.")
                all_passed = False
                continue

            # For strings, check it's not empty or a placeholder.
            if isinstance(value, str):
                if value.strip() in PLACEHOLDER_VALUES:
                    print(
                        f"[prerequisite_gate] FAIL: '{subagent_name}.{key}' contains a placeholder value: '{value}'."
                    )
                    all_passed = False

            # For lists (pain_points), check every item is real.
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if not item or (isinstance(item, str) and item.strip() in PLACEHOLDER_VALUES):
                        print(
                            f"[prerequisite_gate] FAIL: '{subagent_name}.{key}[{i}]' is empty or a placeholder."
                        )
                        all_passed = False

    if all_passed:
        print("[prerequisite_gate] PASS: All subagent results contain real data. Proceeding to synthesis.")

    return all_passed
