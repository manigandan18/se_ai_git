import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# 1. Read keys from .env (lowercase names, same as earlier project)
load_dotenv()
openai_key = os.getenv("open_ai_api_key")
langsmith_key = os.getenv("langsmith_api_key")

if not openai_key:
    raise ValueError("open_ai_api_key not found in .env")
if not langsmith_key:
    raise ValueError("langsmith_api_key not found in .env")

# 2. Enable LangSmith tracing (must happen BEFORE the first invoke)
os.environ["LANGSMITH_TRACING"] = "true"
os.environ["LANGSMITH_API_KEY"] = langsmith_key
os.environ["LANGSMITH_PROJECT"] = "Lang_trade_app"

# 3. The model
llm = ChatOpenAI(model="gpt-4o-mini", api_key=openai_key)

# 4. Three prompts: cheap -> medium -> expensive
prompts = [
    "What is an Opening Range Breakout? Answer in one line.",
    "Compare an ATR-based stop loss vs a fixed % stop loss for Nifty intraday trading.",
    "Write a complete Opening Range Breakout playbook for Nifty intraday: "
    "entry rules, stop loss, targets, position sizing and risk rules.",
]

# 5. Send each prompt and print the answer
for i, p in enumerate(prompts, start=1):
    print(f"\n===== Prompt {i}: {p}")
    print(llm.invoke(p).content)