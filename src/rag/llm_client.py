import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

OPENAI_MODEL = os.getenv("OPENAI_MODEL")

client = OpenAI()


def generate_answer(system_prompt, user_prompt, max_tokens=2000):
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        max_completion_tokens=max_tokens
    )

    choice = response.choices[0]
    raw_answer = choice.message.content

    return {
        "answer": raw_answer.strip() if raw_answer else "",
        "raw_response": raw_answer,
        "finish_reason": choice.finish_reason,
        "model": OPENAI_MODEL,
        "usage": {
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens
        }
    }
