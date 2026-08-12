# Multi-Agent Customer Support System

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![CrewAI](https://img.shields.io/badge/CrewAI-1.0+-purple.svg)](https://www.crewai.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Four specialized AI agents collaborating on customer support tickets, built with
CrewAI, FastAPI and Google Gemini — by **Jahnavi Bollineni**.

Most support bots are one prompt behind a chat box. This models an actual
support desk: a front-line rep, a technical specialist, an escalation manager
and a QA reviewer, each with its own role, temperature and delegation rules. A
password reset and a production outage don't take the same path.

## The agents

| Agent | Role | Tools | Delegates | Temp |
|---|---|---|---|---|
| Support | First-line responses, general inquiries | — | Yes | 0.7 |
| Technical | Diagnosis of complex technical issues | 2 | No | 0.5 |
| Escalation | Coordinates agents on high-priority issues | — | Yes | 0.6 |
| QA | Reviews responses for accuracy and tone | — | No | 0.3 |

### Tools

The Technical agent is the only one with tools, so its diagnoses are grounded in
real records instead of recalled from the model:

- **`search_knowledge_base`** — ranked keyword search over curated
  troubleshooting articles in [`knowledge_base.json`](backend/data/knowledge_base.json),
  weighting tag matches above title above body.
- **`search_resolved_tickets`** — retrieval over this deployment's own
  **resolved** tickets, so a recurring issue reuses its proven fix. Unresolved
  tickets are excluded — they have no verified answer.

Both are `crewai.tools.BaseTool` subclasses with Pydantic `args_schema`, so the
agent calls them with validated arguments. Its backstory instructs it to search
before answering, cite the article or ticket id it used, and say so plainly when
nothing matches rather than inventing a documented fix.

Routing lives in [`crew_manager.py`](backend/agents/crew_manager.py):

| Trigger | Path |
|---|---|
| `low` / `medium` priority | Support → QA |
| `high` / `urgent` priority | Escalation coordinating Support + Technical → QA |
| Technical keywords¹ on auto-routed messages | Escalated path |

¹ `error`, `bug`, `crash`, `install`, `configure`, `api`, `database`, `server`

## Quick start

Requires Python 3.10+ and a Gemini API key.

```bash
pip install -r requirements.txt && cp .env.example .env
```

Add your key to `.env`, then:

```bash
python main.py
```

Chat UI at <http://localhost:8000/chat>, API docs at <http://localhost:8000/docs>.
The database is created on first run. See [QUICKSTART.md](QUICKSTART.md) for a
fuller walkthrough.

## API

```bash
curl -X POST http://localhost:8000/api/support/message \
  -H "Content-Type: application/json" \
  -d '{"customer_id":"customer_001","message":"I need help with my account","priority":"medium"}'
```

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/support/message` | Route a message to the agents |
| `POST` | `/api/support/ticket` | Create a ticket and start a conversation |
| `POST` | `/api/tickets` | Create a ticket |
| `GET` | `/api/tickets` | List tickets (`skip`, `limit`) |
| `GET` | `/api/tickets/{id}` | Get one ticket |
| `GET` | `/api/tickets/customer/{customer_id}` | A customer's tickets |
| `PATCH` | `/api/tickets/{id}` | Update a ticket |
| `DELETE` | `/api/tickets/{id}` | Delete a ticket |
| `POST` | `/api/conversations` | Create a conversation |
| `GET` | `/api/conversations/{id}` | Get a conversation with messages |
| `GET` | `/api/conversations/ticket/{ticket_id}` | Get a ticket's conversation |

## Configuration

Environment variables, documented in [`.env.example`](.env.example) and loaded
automatically from `.env`:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `GEMINI_API_KEY` | Yes | — | Authenticates the agents |
| `GEMINI_MODEL` | No | `gemini-3-flash-preview` | Model the agents run on |
| `DATABASE_URL` | No | `sqlite:///./customer_support.db` | Database connection |
| `ALLOWED_ORIGINS` | No | `*` | CORS origins — restrict in production |

## Structure

```
backend/
├── agents/          # CrewAI agents; crew_manager.py holds routing
│   └── tools/       # BaseTool implementations for the Technical agent
├── api/main.py      # FastAPI app and endpoints
├── database/        # Engine, session, table creation
├── data/            # Knowledge base articles
├── models/          # SQLAlchemy + Pydantic (ticket, conversation)
├── services/        # Business logic
└── utils/           # Gemini model factory
frontend/templates/  # Chat interface
tests/               # Unit and integration tests
```

Stack: CrewAI · FastAPI · Gemini · SQLAlchemy/SQLite (PostgreSQL via
`DATABASE_URL`) · pytest · ruff. See [ARCHITECTURE.md](ARCHITECTURE.md) for data
flow and schema.

## Development

```bash
pytest && ruff check . && ruff format .
```

Lint and test config live in `pyproject.toml`; GitHub Actions runs the same
checks on every push and pull request.

## Roadmap

WebSocket streaming · per-agent analytics · ML-based routing · sentiment-driven
escalation · Docker packaging

## Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
and [SECURITY.md](SECURITY.md).

MIT © 2026 Jahnavi Bollineni — see [LICENSE](LICENSE).
