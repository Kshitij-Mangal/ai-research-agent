# AI Research Agent

An AI-powered research system that uses multiple specialized AI agents, web search, and Retrieval-Augmented Generation (RAG) to generate structured research reports.

The system retrieves relevant information from previously generated reports, performs fresh web research, analyzes the findings, and produces a comprehensive Markdown report.

## Features

- **Multi-Agent Architecture:** Three specialized AI agents for research, analysis, and report writing.
- **Web Research:** Uses web search to collect information from multiple sources.
- **Retrieval-Augmented Generation (RAG):** Retrieves relevant context from previously generated research reports.
- **Semantic Search:** Uses Gemini embeddings and PostgreSQL with pgvector to find relevant document chunks.
- **Persistent Storage:** Stores research jobs, reports, sources, agent execution details, and document embeddings in PostgreSQL.
- **REST API:** FastAPI endpoints to submit research jobs and retrieve reports, sources, and job status.
- **Execution Tracking:** Tracks individual agent execution status and execution time.

## Architecture

```mermaid
flowchart TD
    A[User Research Query] --> B[FastAPI / CLI]
    B --> C[Research Pipeline]

    C --> D[RAG Retrieval]
    D --> E[PostgreSQL + pgvector]
    E --> D

    D --> F[Research Agent]
    F --> G[Web Search]
    G --> F

    F --> H[Research Findings]
    H --> I[Analysis Agent]
    I --> J[Analysis Results]

    J --> K[Report Writer]
    K --> L[Final Research Report]

    L --> M[PostgreSQL]
    L --> N[RAG Ingestion]
    N --> O[Chunking]
    O --> P[Gemini Embeddings]
    P --> E
```

## How It Works

The research pipeline follows these steps:

1. **Research Submission:** The user submits a research topic through the CLI or FastAPI.
2. **RAG Retrieval:** The system generates a query embedding and retrieves semantically similar chunks from previous research reports.
3. **Research Agent:** Uses Agno and web search tools to gather fresh information. Previous research is provided as background context.
4. **Source Extraction:** Extracts source titles and URLs from the research output and stores them in PostgreSQL.
5. **Analysis Agent:** Evaluates findings, identifies trends, compares information, and highlights contradictions or unsupported claims.
6. **Report Writer:** Combines research findings and analysis into a structured Markdown report.
7. **Report Storage:** Saves the generated report in PostgreSQL.
8. **RAG Ingestion:** Splits the new report into chunks, generates embeddings, and stores them in PostgreSQL using pgvector.

The next research request can retrieve relevant information from previously generated reports.

## Tech Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| AI Agent Framework | Agno |
| LLM | Google Gemini |
| Web Search | Agno WebSearchTools |
| Embeddings | Gemini Embedding API |
| Backend | FastAPI |
| Database | PostgreSQL |
| Vector Search | pgvector |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Testing | Pytest |

## RAG Implementation

The project implements a basic RAG pipeline using PostgreSQL and pgvector.

### 1. Document Chunking

Generated Markdown reports are divided into smaller chunks using a Markdown-aware chunking strategy.

- Default chunk size: 500 words.
- Default overlap: 50 words.
- Preserves section headings.
- Handles long sections using overlapping chunks.
- Avoids treating headings inside fenced code blocks as document headings.

### 2. Embedding Generation

Gemini's `gemini-embedding-001` model converts document chunks into numerical vectors.

- Embedding dimension: 768.
- Uses document and query-specific retrieval task types.

### 3. Vector Storage

Embeddings and associated chunk metadata are stored in PostgreSQL using the pgvector extension.

### 4. Semantic Retrieval

When a new research query arrives:

1. Generate its query embedding.
2. Compare it with stored document embeddings using cosine distance.
3. Retrieve the most similar chunks.
4. Apply a similarity threshold.
5. Pass relevant previous research to the Research Agent.

This allows the system to reuse information from earlier reports instead of relying exclusively on fresh web searches.

## Database Design

The project uses PostgreSQL with SQLAlchemy.

Main tables:

| Table | Purpose |
|---|---|
| users | Stores user account information |
| research_jobs | Stores research topics and execution status |
| sources | Stores research source titles and URLs |
| reports | Stores generated research reports |
| agent_runs | Tracks agent execution status and duration |
| document_chunks | Stores report chunks and vector embeddings |

UUIDs are used as primary keys. Relationships and foreign keys connect research jobs with their reports, sources, and agent execution records.

## REST API

The FastAPI application exposes the following endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API and database connectivity |
| POST | `/research` | Submits a new research job |
| GET | `/research/{research_id}` | Retrieves research job status |
| GET | `/research/{research_id}/report` | Retrieves generated reports |
| GET | `/research/{research_id}/sources` | Retrieves collected sources |

### Submit a Research Job

**Request**

```http
POST /research
Content-Type: application/json
```

```json
{
  "topic": "Challenges of commercializing solid-state batteries"
}
```

**Response**

```json
{
  "message": "Research job submitted successfully",
  "research_id": "your-research-uuid",
  "status": "pending"
}
```

The API returns HTTP 202 and schedules the research pipeline using FastAPI BackgroundTasks.

Interactive API documentation is available at:

`http://127.0.0.1:8000/docs`

## Project Structure

```text
ai-research-agent/
│
├── agents/
│   ├── researcher.py
│   ├── analyst.py
│   └── writer.py
│
├── app/
│   ├── database.py
│   ├── models.py
│   └── main.py
│
├── rag/
│   ├── chunker.py
│   ├── embeddings.py
│   ├── ingestion.py
│   └── retrieval.py
│
├── repositories/
│   ├── chunk_repository.py
│   ├── research_repository.py
│   └── retrieval_repository.py
│
├── migrations/
│   └── versions/
│
├── tests/
│   ├── test_chunker.py
│   ├── test_chunk_repository.py
│   ├── test_embeddings.py
│   └── test_ingestion.py
│
├── agent.py
├── alembic.ini
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10+
- PostgreSQL
- pgvector PostgreSQL extension
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
cd ai-research-agent
```

### 2. Create a Virtual Environment

**Windows CMD:**

```cmd
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```cmd
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

```env
GOOGLE_API_KEY=your_google_api_key

DB_USER=postgres
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ai_research_db
```

Never commit your `.env` file or expose your API key.

### 5. Configure PostgreSQL

Create the database:

```sql
CREATE DATABASE ai_research_db;
```

Ensure the pgvector extension is installed and enabled:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 6. Apply Database Migrations

```cmd
python -m alembic upgrade head
```

### 7. Run the Research Agent

**CLI:**

```cmd
python agent.py
```

**FastAPI:**

```cmd
uvicorn app.main:app --reload
```

Open the interactive API documentation:

`http://127.0.0.1:8000/docs`

## Running Tests

Run the test suite:

```cmd
python -m pytest -v
```

The test suite covers:

- Markdown-aware chunking.
- Chunk persistence and repository validation.
- Embedding generation.
- RAG ingestion.

Some embedding tests require a valid Gemini API key and network access.

## Current Limitations

- FastAPI BackgroundTasks runs jobs inside the application process; it is not a durable distributed job queue.
- Research quality depends on the reliability of web sources and LLM outputs.
- RAG retrieval can return irrelevant or overlapping chunks.
- Source extraction does not independently guarantee that every source or claim has been verified.
- The current implementation is a local project and has not yet been deployed.

## Future Improvements

- Deploy the FastAPI application to a cloud platform.
- Introduce durable background job processing.
- Add stronger source verification and report evaluation.
- Improve retrieval quality with better ranking and filtering.

---

**Project:** AI Research Agent  
**Core Focus:** Multi-Agent Systems, RAG, Semantic Search, Backend Development, and PostgreSQL.


## Screenshots

### API Documentation
![API Documentation](screenshots/api-docs.png)

### Multi-Agent Execution
![Agent Execution](screenshots/agent-execution.png)

### Generated Research Report
![Generated Report](screenshots/generated-report.png)

### PostgreSQL Database
![Database Results](screenshots/database.png)
