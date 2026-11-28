
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL")

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY is not configured")

if not OPENAI_MODEL:
    raise ValueError("OPENAI_MODEL is not configured")

client = OpenAI(api_key=OPENAI_API_KEY)


def generate_answer(
    system_prompt,
    user_prompt,
    max_tokens=1000
):
    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            max_completion_tokens=max_tokens
        )

        answer = response.choices[0].message.content

        if not answer:
            raise ValueError("LLM returned an empty response")

        return {
            "answer": answer.strip(),
            "model": OPENAI_MODEL,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
        }

    except Exception as error:
        raise RuntimeError(
            f"LLM answer generation failed: {error}"
        ) from error
