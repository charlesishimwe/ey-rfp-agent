from pathlib import Path


def test_critic_retry_prompts_preserve_independent_review_contract():
    source = Path("src/agents/engine.py").read_text()

    required_contract_rules = [
        "Never infer requirement meaning from an ID or heading.",
        "Do not penalize the solution for capabilities the RFP does not request.",
        "A traceability register is an index, never an implementation component.",
        "Distinguish proposed design from deployed or tested implementation.",
        "Provide exactly two distinct, relevant correction approaches.",
        "Do not invent findings to reach the maximum of 14.",
        "Python calculates the total and determines approval.",
    ]

    for rule in required_contract_rules:
        assert rule in source, f"Missing retry contract rule: {rule}"

    headings = [
        "INDEPENDENT RFP SOLUTION REVIEW — INVALID SCORE RECOVERY",
        "INDEPENDENT RFP SOLUTION REVIEW — SCORING RETRY",
    ]

    for heading in headings:
        position = source.find(heading)
        assert position >= 0, f"Missing retry prompt: {heading}"

        opening = source.rfind('f"""', 0, position)
        closing = source.find('"""', position)

        assert opening >= 0 and closing > position
        prompt_source = source[opening:closing]

        assert "{critic_retry_contract}" in prompt_source, (
            f"Retry prompt does not interpolate the contract: {heading}"
        )
