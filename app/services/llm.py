import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY", "your-fallback-key-here"),
    base_url="https://openrouter.ai/api/v1"  # URL dịch vụ bạn đang dùng
)

def call_llm(prompt: str, system_prompt: str = None) -> str:
    messages = [{"role": "user", "content": prompt}]
    if system_prompt:
        messages.insert(0, {"role": "system", "content": system_prompt})
    res = client.chat.completions.create(
        model="openrouter/elephant-alpha",
        messages=messages,
        temperature=0.4
    )
    return res.choices[0].message.content.strip()
