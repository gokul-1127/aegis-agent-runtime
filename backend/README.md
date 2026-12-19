# AEGIS backend

## Requirements

- Python 3.11–3.13 recommended for CI parity
- pip

## Install and test

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

## Run the API

```bash
uvicorn app.main:app --reload
```

API docs: `http://127.0.0.1:8000/docs`.

## Providers

The default provider is MockProvider:

```env
LLM_PROVIDER=mock
MOCK_PROVIDER_ENABLED=true
```

For Ollama, start an Ollama server and make the selected model available:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2
OLLAMA_TIMEOUT_SECONDS=120
```

A task input with a non-empty `prompt` field is sent as the prompt. Otherwise,
the structured JSON input is serialized into a general task prompt.

## Workflows

Create a workflow with ordered steps. `depends_on` contains zero-based indexes
of prerequisite steps and may only refer to earlier steps. Execute with
`POST /api/v1/workflows/{workflow_id}/execute`. A failed prerequisite blocks
its dependants; independent steps are still attempted. This version executes
steps sequentially.

## API protection

Set `API_KEY` to require the `X-API-Key` header for mutating API routes.
Leave it unset for local development. Do not place a production API key in a
browser-exposed frontend environment variable. Put an authenticated backend
proxy in front of the dashboard before enabling API-key protection in a public
deployment.

Never commit real credentials or local `.env` files.
