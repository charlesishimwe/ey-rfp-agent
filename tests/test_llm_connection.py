from src.llm_service import generate_response


def test_llm_returns_response():
    prompt = """
    You are an enterprise AI solution architect.

    Explain in three bullet points why an AI agent
    should analyze an RFP before proposing a solution.

    Be concise and professional.
    """

    response = generate_response(prompt)

    assert isinstance(response, str)
    assert len(response.strip()) > 20

    print("\nMODEL RESPONSE:\n")
    print(response)
