from dataclasses import dataclass

from openai import OpenAI

from app.config import settings


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    model: str


def get_client() -> OpenAI:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not set. Add it to your .env file.")
    return OpenAI(
        api_key=settings.groq_api_key,
        base_url=settings.llm_base_url,
        timeout=30.0,   # never wait forever on a slow API
        max_retries=3,  # the library retries with exponential backoff
    )


def complete(system: str, user: str, temperature: float = 0.2) -> LLMResult:
    client = get_client()
    response = client.chat.completions.create(
        model=settings.llm_model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    usage = response.usage
    return LLMResult(
        text=(response.choices[0].message.content or "").strip(),
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
        model=settings.llm_model,
    )