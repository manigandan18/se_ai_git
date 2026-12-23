import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

load_dotenv()

llm = ChatOpenAI(
    model="gpt-4o-mini",
     temperature=0,        # Stage 4: remove the # for steadier answers
    api_key=os.getenv("open_ai_api_key"),
)

messages = [
    SystemMessage(content=(
        "You suggest breakfast ideas. "
        "Healthy means: high in protein or fibre, low in added sugar, "
        "and not deep-fried. "
        "Format: a numbered list, one line each, "
        "with no introduction, no closing line and no markdown."
    )),
    HumanMessage(content="Give me exactly 5 healthy breakfast ideas."),
]

reply = llm.invoke(messages)

print(reply.content)
print("---")
print("Total tokens:", reply.usage_metadata["total_tokens"])


full = None
for chunk in llm.stream(messages):
    print(chunk.content, end="", flush=True)          # show each piece now
    full = chunk if full is None else full + chunk    # join the pieces

print("\n---")
if full.usage_metadata:
    print("Total tokens:", full.usage_metadata["total_tokens"])