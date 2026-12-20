# RAG_document_scrapper

Ask questions about any PDF and get answers based only on that document, along with the pages that were searched.

## Features

- Upload PDFs and choose which one to ask about
- Set K (how many chunks to retrieve) and temperature
- Says "I could not find this in the document" when the answer isn't there
- Runs locally in Docker, and keeps your PDFs after a restart

## Built with

| Part | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | FastAPI |
| RAG pipeline | LangChain |
| Vector database | Chroma |
| Embeddings | OpenAI `text-embedding-3-small` |
| Chat model | OpenAI `gpt-4o-mini` |

## How it works

1. **Add a PDF:** read the text, split it into chunks, create embeddings and store them in Chroma.
2. **Ask a question:** embed the question, find the K closest chunks and send them to the chat model, which writes the answer.

## Run with Docker

You need Docker Desktop and an OpenAI API key with billing enabled.

1. Create your `.env` file, then replace the placeholder with your key:

   ```bash
   cp .env.example .env
   ```

2. Build and start the app:

   ```bash
   docker compose up --build -d
   ```

3. Open http://localhost:8501. The API test page is at http://localhost:8000/docs.

To stop the app:

```bash
docker compose down
```

Adding `-v` to that command also deletes the stored PDFs.

## Run without Docker

You need Python 3.12 and the same `.env` file.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install --only-binary=:all: -r backend/requirements.txt -r frontend/requirements.txt
```

Start the backend:

```bash
uvicorn main:app --app-dir backend --reload --reload-dir backend --port 8000
```

In a second terminal, activate `.venv` again and start the frontend:

```bash
streamlit run frontend/app.py
```

## API

| Endpoint | Purpose |
|---|---|
| `GET /health` | Check that the API is running |
| `GET /documents` | List the indexed PDFs |
| `POST /upload` | Save and index a PDF |
| `POST