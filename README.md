# DSA Guide — AI-powered DSA learning platform

DSA Guide is a web application for learning, practising, and revising Data Structures and Algorithms. It combines a problem-practice workflow with AI-assisted explanations and learning utilities.

> **Live app:** https://ai-agent-iota-flax.vercel.app/

## What it includes

- **DSA practice:** browse and work through a curated problem bank and topic-based practice.
- **AI assistance:** generate explanations and learning guidance using configurable LLM providers.
- **Code execution:** submit code to the configured Judge0 service for execution.
- **Dry-run visualizer:** step through supported code examples to understand how an algorithm changes state.
- **Learning workspace:** notes, revision and memory-related utilities.
- **Progress features:** learning activity and XP-related functionality.
- **Backend API:** FastAPI routers and services, with SQLite for local development and PostgreSQL support through configuration.

The application currently uses a lightweight HTML/CSS/JavaScript frontend served by FastAPI. AI provider configuration supports OpenAI-compatible endpoints such as Groq, Gemini and OpenRouter.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, vanilla JavaScript |
| AI providers | OpenAI-compatible APIs (Groq, Gemini, OpenRouter) |
| Retrieval | Embeddings and NumPy-based similarity search |
| Code execution | Judge0 integration |
| Database | SQLite locally; PostgreSQL when configured |
| Tests | pytest, HTTPX |
| Deployment configuration | Vercel |

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/Harsh-om1729/AI-Agent.git
cd AI-Agent
```

### 2. Start the application

The helper script creates a virtual environment, installs `requirements.txt`, and starts the server:

```bash
python3 run.py
```

Open http://127.0.0.1:8000.

You can also start it manually:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Environment configuration

Copy the example environment file:

```bash
cp .env.example .env
```

Add the API keys for the services you want to enable. The app can use the configured LLM providers in its fallback order. Add a Judge0/RapidAPI key to enable remote code execution.

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Groq LLM provider |
| `GEMINI_API_KEY` | Gemini LLM provider |
| `OPENROUTER_API_KEY` | OpenRouter LLM provider |
| `JUDGE0_KEY` | Judge0 code execution |
| `DATABASE_URL` | Optional PostgreSQL connection |
| `LANGUAGE` | AI explanation language setting |
| `CODE_RUNS_PER_DAY` | Optional per-user daily code-run limit |

Never commit your real `.env` file or API keys. Use `.env.example` as the template.

## Run tests

```bash
python -m pytest
```

The test suite is located in `tests/`. Tests should use temporary databases and mocked external services; live provider credentials should not be required for the normal test run.

## Project structure

```text
app/
  agents/       # Agent workflows
  llm/          # LLM client and prompts
  rag/          # Embedding and retrieval utilities
  routers/      # FastAPI endpoints
  services/     # Business logic
  db.py         # Database setup and access
  main.py       # FastAPI application entry point
web/
  index.html    # Main application shell
  static/       # CSS, JavaScript and visualizer assets
ml/             # ML-related code and notebooks
docs/           # Project and implementation documentation
tests/          # Automated tests
run.py          # Local development launcher
```

## Deployment notes

The repository includes a Vercel configuration. Before deploying, configure the required environment variables in the hosting dashboard and verify database persistence for the selected hosting environment. Do not assume a local SQLite file is durable on serverless infrastructure.

## Roadmap

See [docs/IMPROVEMENT_ROADMAP.md](docs/IMPROVEMENT_ROADMAP.md) for prioritized engineering and product improvements.

## Contributing

1. Create a feature branch.
2. Keep changes focused and add tests for behaviour changes.
3. Run `python -m pytest` before opening a pull request.
4. Describe the user-facing impact and any configuration changes.

## Security

Please do not report credentials or vulnerabilities in public issues. Rotate any accidentally exposed API key immediately and report security concerns privately to the repository owner.
