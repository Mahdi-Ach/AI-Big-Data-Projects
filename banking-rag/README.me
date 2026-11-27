# Banking RAG – Intelligent Banking Document Assistant

An intelligent document retrieval and question-answering system based on **Retrieval-Augmented Generation (RAG)**, designed to make banking documentation accessible through natural language queries.

The application combines semantic search, keyword search, hybrid retrieval, reranking and context-aware generation to provide answers grounded in banking documents, with source references and document metadata.

---

## Table of Contents

- [Overview](#overview)
- [Project Objectives](#project-objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [RAG Pipeline](#rag-pipeline)
- [Document Management](#document-management)
- [Technology Stack](#technology-stack)
- [Database Design](#database-design)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Configuration](#configuration)
- [Evaluation and Testing](#evaluation-and-testing)
- [Reliability and Limitations](#reliability-and-limitations)
- [Future Improvements](#future-improvements)

---

## Overview

Banking RAG is a document-oriented AI assistant that enables users to ask questions about banking information using natural language.

Traditional document consultation often requires users to manually search through multiple PDF files, compare different versions and identify the information relevant to their situation.

This project addresses that challenge by combining information retrieval techniques with Large Language Models (LLMs).

Instead of relying exclusively on the knowledge embedded in a language model, the system retrieves relevant information from a document database and uses it as context for answer generation.

The objective is to produce answers that are:

- Grounded in retrieved documentation.
- Supported by identifiable sources.
- Sensitive to document versions and validity periods.
- Able to recognize when the available information is insufficient.
- More traceable and controllable than standalone LLM responses.

**Important:** The project uses fictional banking documents for development and testing. It is not connected to a real banking institution or production banking system.

---

## Project Objectives

The main objectives are:

1. Build an end-to-end Retrieval-Augmented Generation architecture.
2. Implement semantic and keyword-based information retrieval.
3. Improve retrieval relevance through hybrid search and reranking.
4. Manage banking documents with versioning and validity metadata.
5. Generate contextual answers with source references.
6. Reduce unsupported answers when information is missing.
7. Provide a web interface for conversations and document administration.
8. Explore reliability challenges specific to financial and banking documentation.

---

## Key Features

### 1. Intelligent question answering

Users can submit natural language questions about banking documents.

The system retrieves relevant document passages, constructs a contextual prompt and uses a language model to generate an answer based on the retrieved information.

### 2. Hybrid information retrieval

The retrieval system combines two complementary approaches:

- **Semantic search:** identifies passages based on conceptual similarity.
- **Keyword search:** identifies passages containing relevant terms and expressions.

Their results are combined using **Reciprocal Rank Fusion (RRF)** to produce a unified ranking.

### 3. Reranking

A reranking stage refines the initial retrieval results to prioritize the passages most relevant to the user's question.

This additional stage helps improve the quality of the context supplied to the generation model.

### 4. Document versioning and validity

Banking documentation can change over time.

The system stores metadata such as:

- Document version.
- Document status.
- Validity start date.
- Validity end date.
- Replacement information.
- Access level and authorization metadata.

Retrieval can distinguish between all documents, current documents and historical documents.

### 5. Source attribution

Generated answers can include references to the documents used during retrieval.

Source information includes:

- Document name.
- Page number.
- Section information when available.
- Retrieved content.

The system also handles missing citation situations through a citation-related warning mechanism.

### 6. Context management

The context builder organizes retrieved passages into a structured context for the language model.

It includes source identifiers and relevant document metadata, while limiting the context size to avoid sending excessively large prompts.

### 7. Document administration

The web application provides a document administration interface for managing the documentation used by the RAG system.

Available interface elements include document listings, statistics, status information and document management operations.

### 8. Conversation management

The assistant interface includes:

- Natural language chat.
- Conversation history.
- Conversation selection.
- New conversation functionality.
- Source and warning display.
- User authentication.

---

## System Architecture

The application is organized into several logical components.

```text
                    USER
                      |
                      v
             Next.js Web Interface
                      |
                      v
                Backend API
                      |
                      v
              RAG Orchestration
                      |
          +-----------+-----------+
          |                       |
          v                       v
    Semantic Search         Keyword Search
          |                       |
          +-----------+-----------+
                      |
                      v
              Reciprocal Rank
                   Fusion
                      |
                      v
                  Reranker
                      |
                      v
               Context Builder
                      |
                      v
                Language Model
                      |
                      v
             Answer + Sources
                      |
                      v
               Web Interface
```

PostgreSQL with pgvector provides persistent storage for documents, chunks and their vector representations.

---

## RAG Pipeline

The core of the project is its Retrieval-Augmented Generation pipeline.

### Step 1 – Document ingestion

Banking documents are imported into the application.

The ingestion process prepares document content and associated metadata for subsequent indexing and retrieval.

### Step 2 – Text segmentation

Document content is divided into smaller passages called chunks.

Each chunk can retain structural information, including:

- Page number.
- Section.
- Chunk index.
- Chunk type.
- Table number.
- Row index.
- Additional metadata.

Preserving this information helps maintain traceability between retrieved content and its original document.

### Step 3 – Embedding generation

Text chunks are transformed into vector representations using an embedding model.

These vectors allow the system to identify semantically related content.

The generated embeddings are stored in PostgreSQL using pgvector.

### Step 4 – Hybrid retrieval

When a user submits a question, the system performs two complementary searches:

**Semantic retrieval**

Finds passages whose vector representations are close to the query representation.

**Keyword retrieval**

Finds passages based on lexical matching.

### Step 5 – Reciprocal Rank Fusion

The results from both retrieval methods are combined using Reciprocal Rank Fusion.

RRF combines ranking positions instead of directly comparing scores produced by different retrieval methods.

This helps create a unified candidate list.

### Step 6 – Reranking

The retrieved candidates are passed through a reranking component.

The objective is to refine the ordering according to the relevance of each passage to the original question.

### Step 7 – Context construction

The context builder selects and organizes the most relevant passages.

The generated context includes structured source identifiers such as:

```text
[S1]
Document: banking_document.pdf
Page: 2
Section: Account Fees
Status: active
Version: 2026
Content: ...
```

The context is limited to a maximum of 6,000 characters in the current implementation.

### Step 8 – Answer generation

The language model receives:

- The user's question.
- The retrieved context.
- Instructions to base the response on the supplied documentation.

The objective is to generate a clear answer while avoiding unsupported information.

### Step 9 – Source presentation

The generated response is returned with the associated source information.

When the retrieved documentation does not contain sufficient information, the assistant can indicate that the answer cannot be established from the available documents.

---

## Document Management

Document lifecycle management is particularly important in banking environments.

A banking document may be replaced by a newer version, become invalid or remain useful as historical documentation.

The project therefore distinguishes between document content and document lifecycle metadata.

### Document metadata

| Field | Description |
|---|---|
| Filename | Original document name |
| Institution | Associated institution |
| Version | Document version |
| Status | Document lifecycle status |
| Valid from | Beginning of validity |
| Valid until | End of validity |
| Replaced by | Reference to a replacement document |
| Access level | Document access classification |
| Roles / Users | Associated access permissions |
| Is fictional | Indicates whether the document is fictional |

### Retrieval modes

The retrieval component supports three document modes:

| Mode | Purpose |
|---|---|
| `all` | Search across all document versions |
| `current` | Search current documentation |
| `historical` | Search historical documentation |

Retrieval can also take a reference date into account when applying document validity filters.

This is important when a question concerns information that may have changed over time.

---

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python |
| Frontend | Next.js |
| Frontend language | TypeScript / React |
| Database | PostgreSQL |
| Vector storage | pgvector |
| Database access | psycopg |
| Environment configuration | python-dotenv |
| Retrieval | Semantic search and keyword search |
| Ranking fusion | Reciprocal Rank Fusion |
| Reranking | Dedicated reranking component |
| Generation | Large Language Model (LLM) |

The exact embedding model, language model and backend API framework should be documented according to the final configuration of the project.

---

## Database Design

The database is organized around two main entities: `documents` and `chunks`.

### Documents

The `documents` table stores document-level information.

It includes:

- Document identification.
- Filename and institution.
- Version and status.
- Validity dates.
- Replacement information.
- Access permissions.
- Fictional-document indicator.

### Chunks

The `chunks` table stores the individual passages extracted from documents.

Its main fields include:

| Field | Description |
|---|---|
| `chunk_id` | Unique chunk identifier |
| `document_id` | Associated document |
| `content` | Extracted text |
| `chunk_type` | Type of passage |
| `page` | Original page number |
| `section` | Associated section |
| `chunk_index` | Position in the document |
| `table_number` | Associated table number |
| `row_index` | Associated table row |
| `embedding` | Vector representation |
| `metadata` | Additional information |

The relationship between documents and chunks allows the system to retrieve individual passages while preserving their original document references.

---

## Project Structure

The project is separated into backend and frontend components.

```text
banking-rag/
│
├── app/
│   ├── embeddings/
│   │   └── encoder.py
│   │
│   ├── retrieval/
│   │   ├── vector_search.py
│   │   ├── keyword_search.py
│   │   ├── hybrid_search.py
│   │   ├── reranker.py
│   │   └── confidence.py
│   │
│   ├── generation/
│   │   ├── context_builder.py
│   │   └── structured_answer.py
│   │
│   └── ...
│
├── frontend/
│   └── app/
│       ├── components/
│       │   ├── Sidebar.tsx
│       │   └── Topbar.tsx
│       │
│       ├── admin/
│       │   └── documents/
│       │
│       ├── login/
│       │
│       ├── page.tsx
│       └── ...
│
├── scripts/
│   ├── evaluate_rag.py
│   └── evaluate_retrieval.py
│
├── tests/
│   └── ...
│
├── data/
│
├── .env.example
├── .gitignore
└── README.md
```

*Note: This is a simplified representation. The directory tree should be adjusted to match the actual repository.*

---

## Installation

This section describes how to install, configure and run Banking RAG from a fresh clone of the repository.

The setup uses Docker for PostgreSQL and pgvector, Python for the backend and Node.js for the frontend.

### 1. Prerequisites

Install the following tools before starting:

| Tool | Purpose |
|---|---|
| Git | Clone the repository |
| Python 3.11+ | Run the backend |
| Node.js 20.9+ | Run the frontend |
| npm | Install frontend dependencies |
| Docker Desktop | Run PostgreSQL |
| pgAdmin 4 (optional) | Manage the database |

Verify your installations:

```bash
git --version
python --version
node --version
npm --version
docker --version
docker compose version
```

Make sure Docker Desktop is running.

### 2. Clone the repository

Open a terminal and execute:

```bash
git clone <YOUR_REPOSITORY_URL>
cd banking-rag
```

### 3. Configure environment variables

Create the root `.env` file.

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

If `.env.example` is not provided, create `.env` manually.

Example configuration:

```env

# PostgreSQL Docker configuration
POSTGRES_PORT=5432
POSTGRES_USER=bank
POSTGRES_PASSWORD=CHANGE_ME
POSTGRES_DB=banking

# Authentication
JWT_SECRET_KEY=GENERATE_A_SECURE_SECRET
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Important:
- Use the same database credentials in the `DB_` and `POSTGRES_` variables.
- Generate a strong database password and JWT secret.
- Never commit `.env` to Git.
- Keep the `.env` file local.

### 4. Start PostgreSQL with Docker

The project uses PostgreSQL with the pgvector extension.

Start the database:

```bash
docker compose up -d postgres
```

Check the container:

```bash
docker compose ps
```

Wait until PostgreSQL reports a healthy status.

Check the logs if necessary:

```bash
docker compose logs postgres
```

### 5. Initialize the database schema

The database schema is stored in:

```text
database/schema.sql
```

For a new, empty PostgreSQL volume, Docker executes the SQL initialization script automatically if it is mounted in `/docker-entrypoint-initdb.d/`.

If the database already exists and the schema has not been applied, execute:

```bash
docker compose exec postgres psql -U bank -d banking -f /docker-entrypoint-initdb.d/01-schema.sql
```

Verify the database tables:

```bash
docker compose exec postgres psql -U bank -d banking -c "\dt"
```

The database contains tables for users, documents, chunks, conversations and messages.

**Note:** Initialization scripts are automatically executed only when PostgreSQL creates a new database data directory. Restarting a container does not execute them again.

### 6. Connect using pgAdmin (optional)

Open pgAdmin 4 and register a new server.

Under the General tab:

```text
Name: Banking RAG
```

Under the Connection tab:

| Field | Value |
|---|---|
| Host name/address | localhost |
| Port | 5432 |
| Maintenance database | banking |
| Username | bank |
| Password | Your configured database password |

Click Save.

You can now browse the database, schemas and tables through pgAdmin.

### 7. Install backend dependencies

Open a new terminal at the project root.

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install the project dependencies:

```bash
pip install -r requirements.txt
```

The backend dependencies include FastAPI, PostgreSQL connectivity, pgvector, sentence-transformers and PDF processing libraries.

### 8. Configure the frontend

Open another terminal.

Navigate to the frontend directory:

```bash
cd frontend
```

Install the Node.js dependencies:

```bash
npm install
```

Create or edit `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

This variable defines the backend API URL used by the frontend.

### 9. Start the application

The backend and frontend must run in separate terminals.

**Terminal 1 – Backend**

Activate the Python virtual environment and start the FastAPI application using its configured Uvicorn entry point:

```bash
uvicorn <MODULE_PATH>:app --host 0.0.0.0 --port 8000
```

Replace `<MODULE_PATH>` with the actual module containing the FastAPI application instance.

**Terminal 2 – Frontend**

Navigate to the frontend directory:

```bash
cd frontend
npm run dev
```

### 10. Access the application

Once both services are running:

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| FastAPI documentation | http://localhost:8000/docs |

### 11. Upload banking documents

After signing in with an administrator account:

1. Open the document administration interface.
2. Select a PDF document.
3. Enter the required document metadata.
4. Configure the document access level.
5. Upload the document.

The ingestion pipeline processes the uploaded PDF, extracts and normalizes its content, creates chunks, generates embeddings and stores the indexed information in PostgreSQL.

Existing PDF files in the upload directory are not automatically indexed at startup unless an automatic ingestion mechanism is configured.

### 12. Stop the application

Stop the frontend and backend using `Ctrl + C` in their respective terminals.

Stop PostgreSQL:

```bash
docker compose down
```

This stops the container while preserving the database volume.

**Warning:** The following command removes the database volume and permanently deletes its stored data:

```bash
docker compose down -v
```

Use it only when you intentionally want to reset the database.

### 13. Troubleshooting

**PostgreSQL connection error**

- Check that Docker Desktop is running.
- Verify that the PostgreSQL container is healthy.
- Check the database credentials and port.
- Verify that the database exists.

**Frontend cannot connect to the backend**

- Check that the backend is running on port 8000.
- Verify `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.
- Check the backend CORS configuration.
- Restart the frontend after modifying environment variables.

**Missing database tables**

- Verify that `database/schema.sql` has been applied.
- Check the PostgreSQL logs.
- Remember that initialization scripts are not executed again on an existing database volume.

**Embedding or generation errors**

- Verify that the required embedding and reranking models are available.
- Check the language model configuration.
- Verify that the configured LLM provider is accessible.
## Configuration

The system requires configuration for its database connection and the components responsible for embeddings, retrieval and answer generation.

Sensitive credentials should be stored in environment variables rather than hardcoded in source files.

The following configuration must reflect the actual deployment environment:

- PostgreSQL connection.
- Embedding model.
- Vector dimensions.
- Language model and provider.
- Reranking model.
- Backend API configuration.

---

## Evaluation and Testing

A RAG system should be evaluated at both the retrieval and generation levels.

The project includes evaluation scripts and tests dedicated to different components.

### Retrieval evaluation

The retrieval evaluation focuses on:

- Relevant document retrieval.
- Semantic search behavior.
- Keyword search behavior.
- Hybrid retrieval performance.
- Reranking relevance.

### Generation evaluation

The answer-generation evaluation should examine:

- Answer relevance.
- Grounding in retrieved context.
- Source attribution.
- Handling of missing information.
- Consistency with document versions and validity dates.

### Component testing

The test suite includes dedicated tests for components such as:

- Context construction.
- Grounded answer generation.
- Hybrid retrieval.
- Reranking.
- Vector database operations.
- Vector search.
- Keyword database operations.

Run the evaluation scripts from the project root according to their configured dependencies:

```bash
python scripts/evaluate_retrieval.py
python scripts/evaluate_rag.py
```

Evaluation results should be reported only after executing the scripts on a documented test dataset.

---

## Reliability and Limitations

Banking documentation requires particular attention to accuracy, traceability and information validity.

The project explores several mechanisms to address these challenges:

**Source traceability**

Responses can be associated with the document passages used to generate them.

**Temporal consistency**

Document versions, statuses and validity dates are stored and can be used during retrieval.

**Missing information**

The assistant is designed to avoid presenting unsupported information as established fact.

**Fictional data**

The current development environment uses fictional banking documentation. Results should not be interpreted as real banking information.

**Scope of validation**

The existence of a source reference does not automatically guarantee that every generated statement is correct. Retrieval quality, numerical consistency and answer grounding still require systematic evaluation.

The project is a technical prototype and should not be used to make financial, legal or banking decisions.

---

## Future Improvements

Potential improvements include:

- More advanced PDF table extraction and structural preservation.
- OCR support for scanned documents.
- Improved numerical validation for banking tariffs and amounts.
- More comprehensive evaluation datasets.
- Retrieval and generation metrics such as Recall@K, MRR and faithfulness.
- More granular role-based access control.
- Improved document lifecycle automation.
- Automated regression testing.
- Docker-based deployment.
- Monitoring, logging and performance optimization.

---

## Author

**Banking RAG – Intelligent Banking Document Assistant**

Personal project focused on Retrieval-Augmented Generation, information retrieval, document intelligence and generative AI.

Developed as an exploration of practical GenAI engineering, combining backend development, vector databases, information retrieval and modern web technologies.