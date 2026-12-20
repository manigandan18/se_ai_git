FROM python:3.12-slim

WORKDIR /app/frontend

COPY frontend/requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt

COPY frontend/ .

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]