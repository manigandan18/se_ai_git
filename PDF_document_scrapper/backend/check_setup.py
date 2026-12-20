import os

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

load_dotenv()  # reads .env

print("Packages: OK")
print("API key:", "FOUND" if os.getenv("OPENAI_API_KEY") else "MISSING")