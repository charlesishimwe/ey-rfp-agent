from src.agents.engine import run_agent
from src.agents.schemas import RequirementsOutput


def analyze_requirements(
    source_text: str,
    feedback: str = "",
    output_language: str = "English",
) -> RequirementsOutput:
    return run_agent(
        "requirements_analyst.txt",
        RequirementsOutput,
        instructions=f"""
Analyze the following original RFP document.

SOURCE DOCUMENT:
{source_text}

Extract requirements with evidence quotations and page numbers.
The page markers in the source identify the original page.
""",
        revision_feedback=feedback,
        output_language=output_language,
    )
