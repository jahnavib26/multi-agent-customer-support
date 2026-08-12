# Test Suite

Unit and integration tests for the Multi-Agent Customer Support System.

## Running

```bash
pytest
```

```bash
pytest tests/unit/test_ticket_service.py -v
```

```bash
pytest tests/unit/test_ticket_service.py::test_create_ticket -v
```

With coverage (requires `pytest-cov`):

```bash
pytest --cov=backend --cov-report=html
```

Configuration lives in `[tool.pytest.ini_options]` in `pyproject.toml`.

## What's covered

### Unit tests

- **`test_ticket_service.py`** — the ticket CRUD surface: create, fetch by id,
  fetch by customer, list, update (including transition to resolved), delete,
  and the missing-ticket paths.
- **`test_conversation_service.py`** — creating conversations with and without a
  ticket, adding and retrieving messages, and lookup by ticket.
- **`test_api_endpoints.py`** — the HTTP layer: root, health, ticket and
  conversation endpoints, 404 handling, and the chat page.

### Integration tests

- **`test_support_flow.py`** — a full support flow from ticket creation through
  to an agent response, plus a multi-message conversation.

## How the tests are isolated

- **Database**: a separate SQLite file (`test_customer_support.db`), with tables
  created and dropped around each test via the `db_session` fixture.
- **Agents**: CrewAI is mocked through the `mock_crew_manager` fixture, so no
  test makes a real Gemini API call or costs anything to run.
- **Environment**: `conftest.py` sets a dummy `GEMINI_API_KEY` so imports that
  read it at module level succeed.

## Fixtures

Shared fixtures, in `conftest.py`:

| Fixture | Provides |
|---|---|
| `db_session` | A fresh database session per test |
| `client` | FastAPI `TestClient` with the DB dependency overridden |
| `sample_ticket_data` | A representative ticket payload |
| `sample_message_data` | A representative message payload |

`mock_crew_manager` is local to `tests/integration/test_support_flow.py`, since
patching `CrewManager` is only needed there.
