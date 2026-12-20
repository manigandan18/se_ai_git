FROM python:3.12-slim

WORKDIR /app/backend

# Install packages first, so Docker can reuse this layer when only code changes
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt

COPY backend/ .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]