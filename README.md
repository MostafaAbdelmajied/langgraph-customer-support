# LangGraph Customer Support

A FastAPI chat app that answers store policy questions and opens MySQL tickets for frustrated customers. It includes a browser chat interface, sample support documents in English and Arabic, and an optional n8n webhook for ticket notifications.

## How a message is handled

For each message, the app searches a local Chroma index for up to three relevant passages. A LangGraph supervisor uses GPT-4o mini to choose one of three routes.

| Route | Example message | Result |
| --- | --- | --- |
| Answer | How long does standard shipping take? | Generates a reply using the retrieved policies. |
| Escalate | This is the worst service ever. Nobody is answering me! | Saves an open ticket in MySQL, optionally notifies n8n, and returns the ticket number in Arabic. |
| Out of scope | Write a poem about the moon. | Returns an Arabic message explaining the assistant's scope. |

Routing is model-driven, so these examples illustrate expected behavior. Only the escalation route creates a ticket.

## Run locally

You'll need Python 3.12, a running MySQL server, and an OpenAI API key with access to `gpt-4o-mini` and `text-embedding-3-small`. Run the commands from the project root so the app can find `data/` and `chroma_db/`.

### 1. Install dependencies

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

If you already have a local `.env`, keep it and compare its settings with `.env.example`.

### 2. Configure MySQL and OpenAI

Run this statement in a MySQL client with permission to create databases.

```sql
CREATE DATABASE IF NOT EXISTS customer_support CHARACTER SET utf8mb4;
```

Edit `.env` with your local settings.

| Variable | Value |
| --- | --- |
| `OPENAI_API_KEY` | Your OpenAI API key |
| `MYSQL_HOST`, `MYSQL_PORT` | Defaults in the template are `127.0.0.1` and `3306` |
| `MYSQL_DB` | `customer_support` |
| `MYSQL_USER`, `MYSQL_PASSWORD` | Credentials for a user that can create tables and indexes, insert rows, and read tickets in this database |
| `N8N_WEBHOOK_URL` | Optional POST webhook URL. Leave blank to disable notifications. |

MySQL must be reachable at startup because the app creates the `tickets` table automatically.

### 3. Index the documents and start the server

```bash
python ingest.py
python app.py
```

Open [the chat](http://127.0.0.1:8000/) or [the interactive API docs](http://127.0.0.1:8000/docs). On subsequent runs, start the server with `python app.py`.

To customize the knowledge base, edit or add UTF-8 `.md` or `.txt` files directly under `data/`. Run `python ingest.py` again to replace the `support_docs` collection. An empty index can produce a handoff message without creating a ticket.

## Try the API

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"query":"How long does standard shipping take?"}'
```

An example response based on the included shipping policy is

```json
{"response":"Standard shipping takes 3–5 business days."}
```

On escalation, the optional n8n webhook receives a JSON POST containing `ticket_id` and `message`. The ticket is saved before notification, so a failed webhook leaves the ticket in MySQL.

## Data and deployment

- Ingestion sends document text to OpenAI. Chat requests send the question and retrieved content to OpenAI. API usage may incur charges.
- Escalated messages are stored in MySQL and sent to n8n when configured. Use sample data for testing.
- Git ignores `.env` and the generated Chroma index. Files in `data/` are included in the repository, so review them before publishing changes.
- The app runs locally without authentication or rate limits. Add access controls and usage limits before exposing it publicly.
