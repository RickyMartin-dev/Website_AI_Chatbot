# Monday — AI Chatbot API

A FastAPI chatbot API for Ricky Martin's personal portfolio website, powered by AWS Bedrock (Claude). Runs as an AWS Lambda function in production.

## Prerequisites

- Python 3.11+
- AWS account with Bedrock access enabled for your chosen model
- Docker + Docker Compose (optional, for containerized local dev)

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Copy the example env file and fill in your values
cp .env.example .env
```

Key values to fill in `.env`:

| Variable | Description |
|---|---|
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | AWS credentials with Bedrock access |
| `API_KEY` | Any string — used to authenticate requests to `/chat` |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins (e.g. `http://localhost:8000`) |
| `BEDROCK_MODEL_ID` | Bedrock model to use (default: `anthropic.claude-3-haiku-20240307-v1:0`) |

## Run Locally

**Option A — uvicorn directly:**
```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

**Option B — Docker Compose:**
```bash
docker compose up
```

The API will be available at `http://localhost:8000`.

## Test

```bash
# Health check
curl http://localhost:8000/health

# Run the test suite (requires real AWS credentials in .env)
pytest tests/
```

## API Usage

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -H "x-api-key: YOUR_API_KEY" \
  -d '{"input": "Who is Ricky?", "session_id": "my-session"}'
```

Response:
```json
{"message": "Ricky is an AI/ML Engineer with 6+ years of experience..."}
```

`session_id` is optional — the API generates one if omitted, but providing a consistent value maintains conversation history within a session.

## Deploy

Push to `main` — GitHub Actions builds the Docker image, pushes to ECR, and updates the Lambda function automatically.
