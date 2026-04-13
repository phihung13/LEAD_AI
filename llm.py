from langchain_ollama import ChatOllama

llm = ChatOllama(model="qwen2.5-coder:1.5b", temperature=0.1)

def call_llm(prompt: str) -> str:
    return llm.invoke(prompt).content.strip()
