# ShopEase AI Support Agent

An AI-powered customer-support backend built with **FastAPI, LangGraph, RAG, and PostgreSQL**. It classifies incoming support messages, answers FAQ questions using a retrieval-augmented generation (RAG) pipeline, and routes order-related problems through a human-approval step before creating a support ticket.

This project focuses on backend workflows and AI orchestration. It exposes REST APIs and does not require a frontend.

## Features

- **AI-based message classification** — categorizes incoming messages as `faq`, `order_issue`, or `other`.
- **RAG-powered FAQ responses** — retrieves relevant FAQ content from ChromaDB and uses an LLM to generate an answer grounded in that context.
- **Human-in-the-loop ticket creation** — pauses the LangGraph workflow and waits for an explicit approval or rejection before creating an order-issue ticket.
- **Persistent workflow state** — uses LangGraph's PostgreSQL checkpointer to save and resume conversations, including interrupted workflows.
- **Persistent support tickets** — stores approved tickets in PostgreSQL.
- **REST API** — exposes chat and approval endpoints through FastAPI.
- **Containerized setup** — uses Docker and Docker Compose to run the API and PostgreSQL.
- **Input validation and error handling** — validates incoming messages and handles missing approvals and upstream service/database failures.

## Tech Stack

| Area | Technology |
|---|---|
| Language | Python |
| API | FastAPI, Uvicorn |
| Agent workflow | LangGraph, LangChain |
| LLM | Groq (`openai/gpt-oss-20b`) |
| Embeddings | Google Gemini embeddings (`gemini-embedding-001`) |
| Vector database | ChromaDB |
| Relational database | PostgreSQL |
| PostgreSQL driver | Psycopg |
| Workflow persistence | `langgraph-checkpoint-postgres` |
| Validation | Pydantic |
| Testing | Pytest, HTTPX / FastAPI TestClient |
| Containerization | Docker, Docker Compose |

## How It Works

```mermaid
flowchart TD
    A[Customer sends a message] --> B[Classify message]
    B -->|FAQ| C[Retrieve FAQ context from ChromaDB]
    C --> D[Generate grounded FAQ response]
    B -->|Order issue| E[Prepare ticket draft]
    E --> F[Pause for human approval]
    F -->|Approved| G[Create ticket in PostgreSQL]
    F -->|Rejected| H[Return rejection response]
    B -->|Other| I[Return fallback response]
```

### FAQ flow

1. The classification node identifies an FAQ question.
2. The retriever searches the FAQ knowledge base in ChromaDB.
3. The retrieved content is added to the prompt as context.
4. The LLM generates an answer using the supplied FAQ context.

### Order-issue flow

1. The classification node identifies an order issue.
2. The workflow prepares a ticket draft and pauses at a LangGraph interrupt.
3. The API returns an `approval_required` response with a `thread_id`.
4. A human submits an approval decision using that same `thread_id`.
5. If approved, the ticket is inserted into PostgreSQL. If rejected, no ticket is created.

LangGraph checkpointing stores the paused workflow state in PostgreSQL, allowing the workflow to resume in a later API request or process.

## Project Structure

The key parts of the project are organized around the API, graph workflow, ticket tool, and RAG pipeline. The structure below is representative; keep any additional files or scripts that exist in your local project.

```text
ai-support-agent/
├── app/
│   ├── main.py                 # FastAPI application and API endpoints
│   ├── graph/
│   │   ├── state.py             # LangGraph state definition
│   │   ├── nodes.py             # Classification and workflow nodes
│   │   └── workflow.py          # Graph construction and compilation
│   ├── rag/                     # FAQ retrieval and indexing logic
│   └── tools/
│       └── tickets.py           # PostgreSQL ticket creation tool
├── tests/
│   └── test_api.py              # API integration tests
├── faq.md                       # FAQ knowledge base
├── requirements.txt
├── Dockerfile
├── compose.yaml
├── .dockerignore
└── .env                         # Local secrets; do not commit
```

## Getting Started

### Prerequisites

- Python 3.13 (for running the application locally)
- Docker and Docker Compose (recommended for the containerized setup)
- A Groq API key
- A Google AI API key for Gemini embeddings, if required by your embedding configuration

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd ai-support-agent
```

### 2. Configure environment variables

Create a `.env` file in the project root. For the Docker Compose setup, use the Compose service name `db` as the PostgreSQL hostname.

```env
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_ai_api_key

# Raw password used when the PostgreSQL container is initialized
POSTGRES_PASSWORD=your_postgres_password

# Use a URL-encoded password in DATABASE_URL.
# For example, @ in the password must be written as %40 in the URL.
DATABASE_URL=postgresql://postgres:your_url_encoded_password@db:5432/shopease_support
```

Use the environment-variable names expected by your code if your embedding client is configured with a different Google API key variable. Do not commit `.env` or share your API keys/passwords.

**Important:** `POSTGRES_PASSWORD` is the raw database password. The password inside `DATABASE_URL` must be URL-encoded where necessary. For example, `@` becomes `%40`. Inside Docker Compose, use `db` as the hostname rather than `localhost`.

### 3. Build and start the containers

From the project root, run:

```bash
docker compose up --build
```

This starts the PostgreSQL service, waits for its health check, builds the FastAPI image, and starts the API.

Once startup completes, open the interactive API documentation:

```text
http://localhost:8000/docs
```

To stop the containers:

```bash
docker compose down
```

The Compose volume keeps PostgreSQL data between normal container stops and restarts. **Do not use `docker compose down -v` unless you intentionally want to remove the database volume and its data.**

### 4. Initialize the support-ticket table

The application creates LangGraph checkpoint tables through `checkpointer.setup()`. The application-specific `support_tickets` table must also exist in the Docker PostgreSQL database.

Open a PostgreSQL shell inside the database container:

```bash
docker compose exec db psql -U postgres -d shopease_support
```

Run this SQL once:

```sql
CREATE TABLE support_tickets (
    ticket_id VARCHAR(20) PRIMARY KEY,
    message TEXT NOT NULL,
    category VARCHAR(30) NOT NULL,
    status VARCHAR(30) DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

Exit the shell:

```sql
\q
```

To inspect created tickets later:

```bash
docker compose exec db psql -U postgres -d shopease_support -c "SELECT * FROM support_tickets;"
```

## API Endpoints

### `GET /`

A simple endpoint to confirm that the API is running.

### `POST /chat`

Submit a customer message. For an ongoing conversation, pass the `thread_id` returned by the API. For a new conversation, omit it and the API generates one.

**Request — FAQ example**

```json
{
  "message": "What is your return policy?"
}
```

**Example response — FAQ**

```json
{
  "thread_id": "<generated-thread-id>",
  "status": "completed",
  "category": "faq",
  "response": "Your FAQ-based answer...",
  "ticket_id": null
}
```

**Request — order issue example**

```json
{
  "message": "My order has not arrived in five days."
}
```

**Example response — approval required**

```json
{
  "thread_id": "<generated-thread-id>",
  "status": "approval_required",
  "approval": {
    "question": "Do you approve creating this support ticket?",
    "ticket": {
      "message": "My order has not arrived in five days.",
      "category": "order_issue",
      "status": "awaiting_approval"
    }
  }
}
```

Save the returned `thread_id`; it is needed to resume the interrupted workflow.

### `POST /approval/{thread_id}`

Approve or reject a pending ticket using the `thread_id` returned by `/chat`.

**Request — approve**

```json
{
  "approved": true
}
```

**Request — reject**

```json
{
  "approved": false
}
```

When approved, the response includes the created `ticket_id`. When rejected, the workflow returns a rejection response and no ticket is created. An approval request without a pending approval returns `404`.

## Testing

The project includes API integration tests for the main flows:

- FAQ request and response
- Order issue requiring approval
- Approved ticket creation
- Rejected ticket flow
- Invalid approval request
- Invalid message validation

Run the tests from the project root:

```bash
python -m pytest -v
```

The tests call the application and its configured AI/database services; configure the required environment variables and make sure the required services and FAQ index are available. The approval test creates a real record in `support_tickets`.

## Error Handling

The API includes handling for common failure cases:

| Scenario | Behaviour |
|---|---|
| Empty or oversized message | FastAPI/Pydantic validation response (`422`) |
| No pending approval for a thread | `404` response |
| Groq API failure | Controlled `502` response |
| PostgreSQL failure | Controlled `503` response |
| FAQ retrieval failure | Friendly FAQ retrieval error response |

## Notes

- A `thread_id` identifies a conversation. Use the same ID when resuming an approval request.
- The PostgreSQL `support_tickets` table stores business records; LangGraph's checkpoint tables store workflow state. They serve different purposes.
- The Docker Compose database is separate from a PostgreSQL instance installed directly on your machine.
- Keep credentials in `.env`; never commit secrets to source control.

## Future Improvements

- Add structured application logging and more targeted exception handling.
- Add ticket retrieval endpoints and more test coverage.
- Add deployment configuration and operational monitoring.

---

Built as a backend-focused project to explore practical **Applied AI Engineering**, RAG, agent workflows, human-in-the-loop design, and persistent state management.
