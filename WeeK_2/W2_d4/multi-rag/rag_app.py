import os
import re
import tempfile

import streamlit as st
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel, Field

# 1. Read the key from the environment (.env uses a lowercase name)
load_dotenv()
APP_NAME = "Multi PDF RAG app"
api_key = os.getenv("open_ai_api_key") or os.getenv("OPENAI_API_KEY")

CHUNK_SIZE = 1000            # default, can be changed on the page
EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4o-mini"
TOP_K = 4                    # best matches from all files together
MAX_PASSAGES = 10            # upper limit after adding one from each file
MANY_PAGES = 4               # this many cited pages means chunks may be too small
TIMEOUT = 30                 # seconds to wait for OpenAI before showing an error
NOT_FOUND = "I can't find this in your documents."
DISAGREE = "The documents disagree."

ANSWER_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "Answer the question using ONLY the numbered passages below. "
     "After each fact, cite the passage it came from, like [1] or [2]. "
     "Cite only passages you really used. Keep the answer short and clear. "
     "If the passages do not contain the answer, reply exactly: {not_found}\n"
     "If two documents give DIFFERENT answers to the same question, start with "
     "exactly: {disagree} Then write one bullet per document with its file name, "
     "its answer and its citation. Never pick a winner or average the values. "
     "Documents about different topics are not a disagreement.\n\n"
     "Passages:\n{context}"),
    ("user", "{question}"),
])


class DeskInfo(BaseModel):
    """What the AI must return after reading a sample of the PDFs."""
    title: str = Field(description="Heading for these documents, 2 to 5 words")
    description: str = Field(description="One short sentence on what they cover")
    questions: list[str] = Field(
        description="Exactly 3 short questions these documents can answer"
    )


DEFAULT_DESK = DeskInfo(
    title="",
    description="Upload one or more PDFs and ask questions about them.",
    questions=[],
)


def load_pdf(file):
    """Turn one uploaded PDF into a list of pages (Documents)."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(file.getvalue())
    try:
        pages = PyPDFLoader(tmp.name).load()
    finally:
        os.remove(tmp.name)

    for page in pages:
        page.metadata["source"] = file.name   # real name, not the temp path
        page.metadata["page"] += 1            # PyPDFLoader counts from 0
    return [p for p in pages if p.page_content.strip()]


def split_pages(pages, chunk_size):
    """Cut pages into chunks. Metadata is copied to every chunk."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_size * 15 // 100
    )
    return splitter.split_documents(pages)


def read_files(files, chunk_size):
    """Load and split every file. Returns all chunks, a report and problems."""
    chunks, report, problems = [], [], []
    for f in files:
        try:
            pages = load_pdf(f)
        except Exception:
            problems.append(f"{f.name}: could not be read (damaged or password protected).")
            continue
        if not pages:
            problems.append(f"{f.name}: no text found. It may be a scanned PDF.")
            continue
        file_chunks = split_pages(pages, chunk_size)
        chunks.extend(file_chunks)
        report.append(f"{f.name}: {len(pages)} pages, {len(file_chunks)} chunks")
    return chunks, report, problems


def build_store(chunks):
    """Embed every chunk and keep them all in ONE FAISS store."""
    embeddings = OpenAIEmbeddings(
        model=EMBED_MODEL, api_key=api_key, timeout=TIMEOUT, max_retries=1
    )
    return FAISS.from_documents(chunks, embeddings)


def describe_files(chunks):
    """Read the first chunk of each file and create a title and questions."""
    first_chunks = {}
    for c in chunks:
        first_chunks.setdefault(c.metadata["source"], c.page_content)
    sample = "\n\n".join(
        f"File: {name}\n{text}" for name, text in list(first_chunks.items())[:10]
    )
    llm = ChatOpenAI(
        model=CHAT_MODEL, temperature=0, api_key=api_key,
        timeout=TIMEOUT, max_retries=1,
    )
    return llm.with_structured_output(DeskInfo).invoke(
        "Below is the start of each document a user uploaded to a Q&A app. "
        "Create a title, a one-line description and 3 questions. "
        "Only ask what the text below can answer.\n\n" + sample
    )


def find_passages(store, question):
    """Best TOP_K passages, plus the best one from every other file.

    Without the second part, one file could fill all the places and we would
    never notice that another file says something different.
    """
    total = store.index.ntotal
    ranked = store.as_retriever(search_kwargs={"k": total}).invoke(question)
    picked = ranked[:TOP_K]
    seen = {d.metadata["source"] for d in picked}
    for d in ranked[TOP_K:]:
        if len(picked) >= MAX_PASSAGES:
            break
        if d.metadata["source"] not in seen:
            picked.append(d)
            seen.add(d.metadata["source"])
    return picked


def stream_answer(question, docs):
    """Yield the answer piece by piece, so it appears as it is written."""
    context = "\n\n".join(
        f"[{n}] {d.metadata['source']}, page {d.metadata['page']}\n{d.page_content}"
        for n, d in enumerate(docs, start=1)
    )
    llm = ChatOpenAI(
        model=CHAT_MODEL, temperature=0, api_key=api_key,
        timeout=TIMEOUT, max_retries=1,
    )
    chain = ANSWER_PROMPT | llm | StrOutputParser()
    return chain.stream(
        {"context": context, "question": question,
         "not_found": NOT_FOUND, "disagree": DISAGREE}
    )


def cited_numbers(answer, total):
    """Find the passage numbers used in the answer: [1], [2] or [1, 2]."""
    found = set()
    for group in re.findall(r"\[([\d,\s]+)\]", answer):
        found.update(int(n) for n in re.findall(r"\d+", group))
    return sorted(n for n in found if 1 <= n <= total)


def show_sources(answer, docs):
    """List file and page for every passage the answer cited."""
    numbers = cited_numbers(answer, len(docs))
    if not numbers:
        if NOT_FOUND not in answer:
            st.warning("This answer did not cite a source, so please check it.")
        return
    labels = {
        n: f"{docs[n - 1].metadata['source']} - page {docs[n - 1].metadata['page']}"
        for n in numbers
    }
    if answer.strip().startswith(DISAGREE):
        st.warning("Your documents give different answers. Check each source below.")
    pages = list(dict.fromkeys(labels.values()))
    st.markdown("**Sources:** " + " | ".join(pages))
    if len(pages) >= MANY_PAGES:
        st.caption(
            f"This answer needed {len(pages)} pages. If that looks like too many, "
            "try a bigger chunk size and build again."
        )
    for n in numbers:
        with st.expander(f"[{n}] {labels[n]}"):
            st.text(docs[n - 1].page_content)


def pick_question(text):
    """Runs when a suggested question is clicked: fill the box and ask it."""
    st.session_state.question = text
    st.session_state.asked = text


# 2. Page setup
st.set_page_config(page_title=APP_NAME, page_icon="📚")
header = st.empty()          # a reserved spot we can fill again later


def show_header(desk):
    with header.container():
        st.title(f"📚 {APP_NAME}")
        if desk.title:
            st.subheader(desk.title)          # created from the uploaded PDFs
        st.caption(desk.description)


show_header(DEFAULT_DESK)

if not api_key:
    st.error("open_ai_api_key not found. Add it to your .env file.")
    st.stop()

# 3. Accept one or many PDFs in one upload
files = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)

if not files:
    st.info("Upload one or more PDFs to begin.")
    st.stop()

names = [f.name for f in files]
if len(names) != len(set(names)):
    st.error("Two files have the same name, so their sources would look the same. "
             "Rename or remove one.")
    st.stop()

chunk_size = st.slider("Chunk size (characters)", 300, 2000, CHUNK_SIZE, step=100)

# 4. Build the index only when the button is clicked
current_setup = (sorted(f.file_id for f in files), chunk_size)

if st.button("Build index", type="primary"):
    st.session_state.pop("store", None)       # forget the old index first
    st.session_state.desk = DEFAULT_DESK
    st.session_state.question = ""
    st.session_state.asked = ""
    st.session_state.pop("last", None)
    with st.spinner("Reading and embedding your PDFs..."):
        chunks, report, problems = read_files(files, chunk_size)
        st.session_state.report = report
        st.session_state.problems = problems
        st.session_state.chunk_count = len(chunks)
        st.session_state.indexed_setup = current_setup
        if chunks:
            try:
                st.session_state.store = build_store(chunks)
            except Exception as e:
                problems.append(f"Embedding failed: {e}")
            else:
                try:
                    st.session_state.desk = describe_files(chunks)
                except Exception:
                    problems.append("Could not create a heading and questions for these files.")

# 5. Is there an index, and does it match the files and chunk size on screen?
if st.session_state.get("indexed_setup") != current_setup:
    st.info("Click **Build index** to index these files.")
    st.stop()

for problem in st.session_state.problems:
    st.warning(problem)

if "store" not in st.session_state:
    st.error("Nothing was indexed. Check the files and click Build index again.")
    st.stop()

show_header(st.session_state.desk)

st.success(
    f"Indexed {st.session_state.chunk_count} chunks "
    f"from {len(st.session_state.report)} file(s)."
)
for line in st.session_state.report:
    st.write("-", line)

# 6. Suggested questions, created from the uploaded PDFs
for i, q in enumerate(st.session_state.desk.questions[:3]):
    st.button(q, key=f"suggested_{i}", on_click=pick_question, args=(q,))

# 7. Ask a question: search, stream the answer, then show its sources
with st.form("ask_form", border=False):
    typed = st.text_input("Ask a question", key="question")
    clicked = st.form_submit_button("Ask", type="primary")

if clicked:
    st.session_state.asked = typed.strip()
    if not typed.strip():
        st.warning("Type a question first.")

question = st.session_state.get("asked", "")

if question:
    last = st.session_state.get("last")
    if last and last["question"] == question:
        st.markdown(last["answer"])           # same question: reuse the answer
    else:
        try:
            with st.spinner("Searching your PDFs..."):
                docs = find_passages(st.session_state.store, question)
                answer = st.write_stream(stream_answer(question, docs))
        except Exception as e:
            st.error(f"Could not answer: {e}")
            st.stop()
        last = {"question": question, "answer": answer, "docs": docs}
        st.session_state.last = last
    show_sources(last["answer"], last["docs"])
