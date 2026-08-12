# Quick Start Guide

Get the Multi-Agent Customer Support System running in a few minutes.

## Prerequisites

- Python 3.10 or higher
- A Gemini API key

## 1. Install

```bash
python -m venv .venv && source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

## 2. Add your API key

Copy the example file and fill in your key:

```bash
cp .env.example .env
```

`.env` is loaded automatically on startup. If you would rather use a shell
variable, that works too:

```bash
export GEMINI_API_KEY="your-api-key-here"
```

On Windows PowerShell:

```powershell
$env:GEMINI_API_KEY="your-api-key-here"
```

## 3. Start the server

```bash
python main.py
```

You should see:

```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

The SQLite database is created automatically on first start.

## 4. Open the interface

Go to <http://localhost:8000/chat>, enter a customer ID (or keep the default
`customer_001`), and send a message. The interactive API docs are at
<http://localhost:8000/docs>.

## Using the API from Python

Send a message:

```python
import requests

response = requests.post(
    "http://localhost:8000/api/support/message",
    json={
        "customer_id": "customer_001",
        "message": "I need help with my account",
        "priority": "medium",
    },
)
print(response.json())
```

Create a ticket:

```python
import requests

response = requests.post(
    "http://localhost:8000/api/tickets",
    json={
        "customer_id": "customer_001",
        "subject": "Account Issue",
        "description": "I cannot log into my account",
        "priority": "high",
    },
)
print(response.json())
```

## Which agent answers?

- **Standard inquiries** (`low` / `medium` priority) go to the **Support Agent**.
- **High priority** (`high` / `urgent`) triggers the **Escalation Agent**, which
  coordinates the Support and Technical agents.
- **Technical keywords** — `error`, `bug`, `crash`, `install`, `configure`,
  `api`, `database`, `server` — push an auto-routed message onto the escalated
  path.
- The **QA Agent** reviews responses on both paths.

Try the same question at `medium` and then `urgent` priority to see the
difference in how many agents get involved.

## Troubleshooting

**"Could not initialize a Gemini model"**
`GEMINI_API_KEY` isn't set, or the Gemini client library is missing. Check your
`.env` and reinstall with `pip install -r requirements.txt`.

**"Module not found" errors**
Make sure your virtual environment is activated and dependencies are installed.

**Database errors**
Delete `customer_support.db` and restart — it will be recreated.

**Port already in use**

```bash
uvicorn backend.api.main:app --port 8001
```

## Next steps

- Read [ARCHITECTURE.md](ARCHITECTURE.md) for the data flow and database schema
- Adjust agent roles and backstories in `backend/agents/`
- Change the routing rules in `backend/agents/crew_manager.py`
