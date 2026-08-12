# Architecture

How the Multi-Agent Customer Support System is put together. For agent roles and
routing rules, see the [README](README.md).

## Layers

```
API        backend/api/main.py            FastAPI endpoints, CORS, lifespan
  ↓
Services   backend/services/              Business logic, DB ↔ agent bridge
  ↓
Agents     backend/agents/                CrewAI crews and orchestration
  ↓
Data       backend/models/, database/     SQLAlchemy models and sessions
```

Each layer only talks to the one below it. The API layer never touches CrewAI
directly — `SupportService` is the only thing that constructs a `CrewManager`,
which keeps agent execution out of the request-handling code and makes the
endpoints trivial to test with the crew mocked.

### Services

| Service | Responsibility |
|---|---|
| `SupportService` | Bridges agents and persistence: resolves the conversation, stores messages, builds context, invokes the crew, updates ticket status |
| `TicketService` | Ticket CRUD, status transitions, customer queries |
| `ConversationService` | Conversation lifecycle, message storage and retrieval |

All three are stateless with classmethod-style operations taking an explicit
`Session`, so the API layer controls transaction scope via FastAPI's `get_db`
dependency.

## Message flow

```
POST /api/support/message
    ↓
SupportService.handle_customer_message()
    ├─ resolve or create conversation (by conversation_id, then ticket_id)
    ├─ persist the customer message
    └─ build context ── conversation history (excluding current message)
                     └─ ticket subject/status/priority, if any
    ↓
CrewManager.process_inquiry(message, context, priority)
    ├─ priority high/urgent ─→ escalated crew: Support → Technical → Escalation
    └─ otherwise            ─→ standard crew: Support
       (QA appended to either when use_qa is set)
    ↓
crew.kickoff()  — sequential process
    ↓
persist agent response (with agent_name)
    ↓
if ticket is "open" → transition to "in_progress"
    ↓
{conversation_id, response, agent, agents_used}
```

Crews are constructed per inquiry rather than held as long-lived objects, so
each request gets a clean task list. Agents themselves are built once when
`CrewManager` is instantiated, and the manager is created lazily on first
request (`get_support_service`) so importing the app — as the tests do — never
requires a Gemini key.

## Tools

Only the Technical agent has tools. The others reason purely from the prompt,
which is deliberate: delegation and routing are the orchestration concern, and
giving every agent retrieval would blur which one is responsible for evidence.

| Tool | Backing store | Returns |
|---|---|---|
| `search_knowledge_base` | `backend/data/knowledge_base.json` | Matching articles with symptoms and documented resolution |
| `search_resolved_tickets` | `tickets` table, `status = resolved` | Prior subject, description and recorded resolution |

Both subclass `crewai.tools.BaseTool` with a Pydantic `args_schema`, so the
agent supplies validated arguments rather than free-form text.

Retrieval is deliberately lexical, not vector-based. Knowledge base scoring
tokenizes the query, drops stopwords, and weights tag matches (×3) above title
(×2) above body (×1). Ticket search discards terms under three characters,
because short fragments `LIKE`-match almost every row. This keeps the system
dependency-free and its ranking explainable; a vector index is the natural
upgrade once the corpus outgrows keyword matching.

Two design points worth noting:

- **Only resolved tickets are searchable.** An open ticket describes a problem
  nobody has fixed yet; surfacing it as precedent would launder an unverified
  guess into an authoritative answer.
- **Tools take a `session_factory` override.** The DB-backed tool is invoked by
  the LLM outside any request scope, so it opens and closes its own session via
  `SessionLocal`, and tests inject the test session instead.

The agent's backstory instructs it to search first, cite the article or ticket
id it relied on, and state plainly when nothing matched — the prompt-level
guard against a grounded-looking answer with no grounding behind it.

## Data model

Three tables, all defined on the single `Base` declared in `models/ticket.py`
(`conversation.py` imports it, which is why one `create_all` covers everything).

**tickets** — `id` · `customer_id` · `subject` · `description` ·
`status` · `priority` · `assigned_agent` · `created_at` · `updated_at` ·
`resolved_at` · `resolution`

- `status`: `open`, `in_progress`, `escalated`, `resolved`, `closed`
- `priority`: `low`, `medium`, `high`, `urgent`

**conversations** — `id` · `ticket_id` (FK, nullable) · `customer_id` ·
`created_at` · `updated_at`

**messages** — `id` · `conversation_id` (FK) · `role` · `content` ·
`agent_name` · `created_at`

- `role`: `user`, `assistant`, `system`, `agent`
- `agent_name` records which agent produced an assistant message

A conversation can exist without a ticket (ad-hoc chat), which is why
`ticket_id` is nullable. Messages cascade-delete with their conversation.

Each model has a SQLAlchemy `*DB` class for persistence and a Pydantic class for
validation and serialization, with `ConfigDict(from_attributes=True)` bridging
the two.

## API design

REST conventions: `GET` retrieve, `POST` create, `PATCH` update, `DELETE`
remove. Endpoints return the serialized Pydantic model directly; errors use
FastAPI's standard shape:

```json
{ "detail": "Ticket not found" }
```

Status codes: `404` for missing resources, `422` for validation failures
(automatic via Pydantic), `500` for agent or server errors. Agent failures are
logged with a full traceback server-side but return a generic message, so
provider errors and keys never reach the client.

## LLM wiring

`utils/gemini_client.create_llm()` is the single place a model is constructed.
It returns a `crewai.LLM` — CrewAI validates the `Agent.llm` field against its
own schema and rejects arbitrary client objects, so a hand-rolled wrapper cannot
be substituted. The model id is prefixed `gemini/` to select CrewAI's Gemini
provider, which calls the `google-genai` SDK directly; that SDK is therefore a
declared dependency here, since CrewAI does not pull it in itself.

Because agent construction is what triggers this validation, the unit tests
build every agent without executing one. That catches LLM misconfiguration at
test time instead of on the first production request, while still costing
nothing to run.

## Configuration

Everything is environment-driven, loaded from `.env` in `backend/__init__.py` so
it applies before any module reads a variable at import time — regardless of
whether the entry point is `main.py`, uvicorn, or pytest. See the README's
configuration table.

## Frontend

A single self-contained HTML page (`frontend/templates/chat.html`) served at
`/chat`, talking to the REST API and keeping conversation state in the browser.
There is no build step and no static-asset pipeline.

## Constraints and trade-offs

- **Sequential crews.** Tasks run in order via `Process.sequential`. Escalated
  inquiries invoke three or four agents in series, so they're meaningfully
  slower than standard ones — the cost of the coordinated response.
- **Synchronous agent calls.** `crew.kickoff()` blocks inside an async endpoint,
  occupying the worker for the duration. Multiple uvicorn workers help; moving
  crew execution to a background queue would help more.
- **Keyword routing.** Agent selection uses a fixed keyword list, which is
  predictable and free but can't read intent. ML-based routing is on the roadmap.
- **SQLite by default.** Fine for development; set `DATABASE_URL` to PostgreSQL
  for concurrent production use.
- **CORS is open by default.** `ALLOWED_ORIGINS` defaults to `*` for local
  development and should be restricted before deployment.

## Scaling

The API is stateless, so instances scale horizontally behind a load balancer
once the database moves off local SQLite. The practical bottleneck is LLM
latency and rate limits rather than application throughput, which makes
background execution and response caching the highest-value additions.

---

Maintained by Jahnavi Bollineni.
