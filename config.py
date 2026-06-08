"""Configuration loader for the Self-Critique Coding Agent."""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

# Load environment variables
load_dotenv(Path(__file__).parent / ".env")

# LLM Provider Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "google").lower()
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.5-flash")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))

# Agent Settings
MAX_REVISIONS = int(os.getenv("MAX_REVISIONS", "2"))
EXECUTION_TIMEOUT = int(os.getenv("EXECUTION_TIMEOUT", "10"))

def get_llm(provider: str = None, model: str = None, temp: float = None):
    """Return a LangChain ChatModel instance based on config."""
    provider = provider or LLM_PROVIDER
    model = model or MODEL_NAME
    temp = temp if temp is not None else TEMPERATURE

    if provider == "google":
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key or api_key.startswith("your-"):
            print("\nError: GOOGLE_API_KEY not set!")
            sys.exit(1)
        return ChatGoogleGenerativeAI(
            model=model,
            temperature=temp,
            api_key=api_key,
        )
    elif provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or api_key.startswith("your-"):
            print("\nError: OPENAI_API_KEY not set!")
            sys.exit(1)
        return ChatOpenAI(
            model=model,
            temperature=temp,
            api_key=api_key,
        )
    elif provider == "deepseek":
        api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("\nError: DEEPSEEK_API_KEY or OPENAI_API_KEY not set!")
            sys.exit(1)
        return ChatOpenAI(
            model=model,
            temperature=temp,
            api_key=api_key,
            base_url="https://api.deepseek.com/v1",
        )
    elif provider == "huggingface":
        api_key = os.getenv("HUGGINGFACEHUB_API_TOKEN") or os.getenv("HF_TOKEN")
        if not api_key:
            print("\nError: HUGGINGFACEHUB_API_TOKEN or HF_TOKEN not set!")
            sys.exit(1)
        return ChatOpenAI(
            model=model,
            temperature=temp,
            api_key=api_key,
            base_url="https://api-inference.huggingface.co/v1"
        )
    else:
        print(f"\nError: Unknown LLM_PROVIDER: {provider}")
        sys.exit(1)


