import argparse
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from config import (
    CHAT_MODEL,
    CHROMA_DIR,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION_NAME,
    DEFAULT_K,
    DEFAULT_TEMPERATURE,
    EMBEDDING_MODEL,
    REASONING_EFFORT,
)

SYSTEM_PROMPT = """You answer questions about a document, using only the context below.

- Treat the question as being about the document, even if its wording is different.
  For example, if the document describes an "Uber-like app" and the question
  says "Uber", answer from the document and mention the difference.
- If the context answers only part of the question, give that part.
- Do not add facts that are not in the context.
- If nothing in the context is relevant, say exactly:
  I could not find this in the document.

Context:
{context}"""

PROMPT = ChatPromptTemplate.from_messages(
    [("system", SYSTEM_PROMPT), ("human", "{question}")]
)


def load_pdf(pdf_path: str) -> list[Document]:
    """Read a PDF and return one Document per page that has text."""
    reader = PdfReader(pdf_path)
    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text()
        if text.strip():
            pages.append(
                Document(
                    page_content=text,
                    metadata={"source": Path(pdf_path).name, "page": page_number},
                )
            )
    if not pages:
        raise ValueError("No text found. This PDF may be a scanned image.")
    return pages


def split_documents(pages: list[Document]) -> list[Document]:
    """Cut the pages into smaller, overlapping chunks."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    return splitter.split_documents(pages)


def get_vector_store() -> Chroma:
    """Open the Chroma database, creating it the first time."""
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=OpenAIEmbeddings(model=EMBEDDING_MODEL),
        persist_directory=CHROMA_DIR,
    )


def index_pdf(pdf_path: str) -> int:
    """Load, split, embed and store one PDF. Returns the number of chunks."""
    chunks = split_documents(load_pdf(pdf_path))
    store = get_vector_store()
    # Remove old chunks of the same file, so running twice makes no duplicates
    store.delete(where={"source": Path(pdf_path).name})
    store.add_documents(chunks)
    return len(chunks)


def list_documents() -> list[str]:
    """Return the names of all indexed PDFs."""
    metadatas = get_vector_store().get(include=["metadatas"])["metadatas"]
    return sorted({metadata["source"] for metadata in metadatas})


def search(
    question: str, k: int = DEFAULT_K, source: str | None = None
) -> list[tuple[Document, float]]:
    """Return the k closest chunks, from one PDF if source is given."""
    where = {"source": source} if source else None
    return get_vector_store().similarity_search_with_score(question, k=k, filter=where)


def answer_question(
    question: str,
    k: int = DEFAULT_K,
    temperature: float = DEFAULT_TEMPERATURE,
    source: str | None = None,
) -> dict:
    """Retrieve k chunks, then ask the LLM to answer from them."""
    chunks = [chunk for chunk, distance in search(question, k, source)]
    # Label each chunk, so the LLM knows which file and page it came from
    context = "\n\n".join(
        f"[{chunk.metadata['source']}, page {chunk.metadata['page']}]\n{chunk.page_content}"
        for chunk in chunks
    )

    llm = ChatOpenAI(
        model=CHAT_MODEL,
        reasoning_effort=REASONING_EFFORT,
        temperature=temperature,
    )
    chain = PROMPT | llm | StrOutputParser()
    answer = chain.invoke({"context": context, "question": question})

    return {"answer": answer, "sources": [chunk.metadata for chunk in chunks]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--pdf", help="index this PDF before asking")
    parser.add_argument("--k", type=int, default=DEFAULT_K)
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    args = parser.parse_args()

    if args.pdf:
        print("Chunks stored:", index_pdf(args.pdf))

    result = answer_question(args.question, args.k, args.temperature)
    print(f"Question: {args.question}")
    print(f"K: {args.k} | Temperature: {args.temperature}")
    print(f"\nAnswer: {result['answer']}")
    print("\nPages used:", [source["page"] for source in result["sources"]])