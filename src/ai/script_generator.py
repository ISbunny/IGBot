from __future__ import annotations

from openai import OpenAI


def generate_reel_scripts(blueprint_text: str, api_key: str, model: str) -> str:
    client = OpenAI(api_key=api_key)

    prompt = (
        "Using this viral blueprint, generate 3 unique short-form reel scripts. "
        "Each script must contain 3 hook variants: Negative Hook, Curiosity Hook, Authority Hook. "
        "Output as Markdown tables with columns: Time | Visual Actions | Audio/Spoken Word.\n\n"
        f"Blueprint:\n{blueprint_text}"
    )

    response = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": "You are a short-form video scriptwriter optimized for viral structure."},
            {"role": "user", "content": prompt},
        ],
    )

    return response.output_text
