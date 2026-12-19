# AEGIS backend

## Requirements

- Python 3.10 or newer
- pip

## Install and test

From this directory:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

## Run the API

```bash
uvicorn app.main:app --reload
```

The API documentation is available at `http://127.0.0.1:8000/docs`.

## Provider configuration

The default provider is the deterministic mock provider. It requires no external
service and is suitable for tests:

```bash
LLM_PROVIDER=mock
MOCK_PROVIDER_ENABLED=true
```

To use Ollama, install and start Ollama separately, pull a model supported by
your machine, and configure the backend environment:

```bash
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2
OLLAMA_TIMEOUT_SECONDS=120
```

The configured model must already be available in the Ollama server. The
backend calls Ollama's non-streaming `/api/generate` endpoint. A task input
with a non-empty `prompt` field is sent as the prompt; otherwise the JSON task
input is serialized into a general task prompt.

Do not commit API keys, credentials, or local `.env` files. The Ollama provider
does not require an API key when connecting to a local Ollama instance.
