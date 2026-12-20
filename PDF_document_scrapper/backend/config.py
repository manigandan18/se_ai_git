from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # makes OPENAI_API_KEY available to LangChain

# Settings used across the backend
PROJECT_DIR = Path(__file__).resolve().parent.parent
CHROMA_DIR = str(PROJECT_DIR / "data" / "chroma")  # where vectors are saved
COLLECTION_NAME = "documents"

CHUNK_SIZE = 1000      # maximum characters in one chunk
CHUNK_OVERLAP = 200    # characters repeated between neighbouring chunks
EMBEDDING_MODEL = "text-embedding-3-small"
DEFAULT_K = 4          # how many chunks to retrieve

# gpt-4o-mini shuts down on 14 Jan 2027.
# To switch: CHAT_MODEL = "gpt-6-luna" and REASONING_EFFORT = "none"
CHAT_MODEL = "gpt-4o-mini"
REASONING_EFFORT = None
DEFAULT_TEMPERATURE = 0.0