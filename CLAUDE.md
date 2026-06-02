# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Enterprise Knowledge Base Agent — a RAG-based enterprise document Q&A system. Users upload documents (PDF, DOCX), the system parses/chunks/embeds them, and employees ask natural language questions with sourced answers.

## Tech Stack

- **Frontend**: Next.js 14 (App Router) + TailwindCSS
- **Backend**: FastAPI + SQLAlchemy (async) + Alembic
- **Database**: PostgreSQL + pgvector
- **LLM**: MiMo API (OpenAI-compatible SDK)
- **Embedding**: BGE-M3 via sentence-transformers (local inference)
- **Doc Parsing**: PyMuPDF (PDF) + python-docx (DOCX)

## Commands

### Docker (recommended)
```bash
cp .env.example .env  # fill in LLM_API_KEY
docker compose up --build
# Frontend: http://localhost:3000
# API docs: http://localhost:8000/docs
```

### Backend (local)
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend (local)
```bash
cd frontend
npm install
npm run dev
```

## Architecture

```
User Query → Query Rewrite (LLM) → Hybrid Retrieval (vector + BM25) → LLM Generate → Answer with Citations
```

### Backend structure (`backend/app/`)
- `main.py` — FastAPI app entry, CORS, router includes, pgvector extension init
- `config.py` — pydantic-settings, all env vars
- `database.py` — async SQLAlchemy engine + session
- `models/` — ORM models: user, knowledge_base, document, chunk (with pgvector Vector column), chat
- `schemas/` — Pydantic request/response models
- `api/` — Route handlers: auth, knowledge_base, document, chat
- `services/` — Core business logic:
  - `document_parser.py` — PDF/DOCX → list of {page_number, text}
  - `chunker.py` — Text splitting with overlap, breaks at sentence/paragraph boundaries
  - `embedder.py` — BGE-M3 embedding (lazy-loaded model singleton)
  - `retriever.py` — Hybrid search: pgvector cosine + PostgreSQL ILIKE keyword, merged via RRF
  - `llm.py` — MiMo API calls via OpenAI SDK, query rewrite, answer generation with system prompt
  - `rag.py` — Full pipeline orchestration with Answer Guard
  - `document_processor.py` — Background task: parse → chunk → embed → store

### Frontend structure (`frontend/src/`)
- `app/login/` — Login/register page
- `app/knowledge-bases/` — KB list with create/delete
- `app/knowledge-bases/[id]/` — Document upload (drag & drop), document list with status
- `app/chat/` — Chat session list with KB selector
- `app/chat/[id]/` — Chat interface with markdown rendering and source citations
- `lib/api.ts` — Axios instance with auth interceptor
- `lib/auth.ts` — Token/user localStorage management

### Data flow for document upload
1. Upload → save file to disk → create Document record (status: pending)
2. Background task: parse (parsing) → chunk (chunking) → embed (indexing) → store chunks in pgvector (ready)
3. Frontend polls every 3s while status is not ready/failed

### RAG pipeline
1. Query rewrite via LLM (if conversation history exists)
2. Hybrid search: pgvector cosine similarity + BM25-style keyword search
3. Merge results with Reciprocal Rank Fusion (RRF)
4. Answer Guard: reject if top score < threshold (0.3)
5. Generate answer with context + source citations via LLM

## Key Design Decisions

- **Answer Guard**: If no relevant chunks found, return "知识库中未找到相关内容" — never fabricate
- **pgvector**: Uses PostgreSQL extension, no separate vector DB needed
- **BGE-M3**: Loaded locally via sentence-transformers (~2GB model, downloads on first run)
- **Auth**: JWT with bcrypt password hashing, stored in localStorage
