# Sanad (sanad-rag)

Sanad is a small **local RAG** app that answers **Arabic** questions from files on your machine. It retrieves relevant policy chunks from PostgreSQL, applies a **score and lexical gate**, then either returns a **truncated excerpt** or an **LLM-generated Arabic answer** with a **source filename** (depending on configuration).

Stack: **Haystack 2**, **PostgreSQL** (pgvector when available), **FastAPI**, and a **React + Tailwind** UI.

**Author:** [Arafat Thabet](https://github.com/Arafat-Thabet) · [Portfolio](https://arafat-thabet.github.io/)

![Sanad UI preview](perview.png)

## Prerequisites

- **Python 3.11+**
- **Node.js 20+** (for the frontend)
- **PostgreSQL** — if the **pgvector** extension is installed, Sanad uses it for vector search; otherwise it falls back to `double precision[]` and in-process cosine similarity
- Optional: GPU not required; the embedding model runs on CPU. **Ollama** is optional for local LLM answers; **NVIDIA NIM** is optional for cloud LLM answers

## Configuration

Copy the example env file and adjust values:

```bash
cp .env.example .env
```

Minimum: set `DATABASE_URL`. See `.env.example` for the full list. Common variables:

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | PostgreSQL connection string |
| `TEST_DATABASE_URL` | Optional separate DB for tests |
| `SANAD_EMBEDDING_MODEL` | Sentence-transformers model (default: `intfloat/multilingual-e5-small`) |
| `SANAD_EMBEDDING_DIM` | Embedding size (default: `384`; must match the model) |
| `SANAD_MIN_RETRIEVAL_SCORE` | Minimum similarity to accept a hit (default: `0.45`) |
| `SANAD_PG_TABLE` | Haystack document table name (default: `sanad_documents`) |
| `SANAD_LLM_PROVIDER` | `nvidia`, `ollama`, or `retrieval_only` |
| `LLM_API_KEY` / `LLM_API_BASE` / `LLM_MODEL` | NVIDIA (OpenAI-compatible) chat API |
| `OLLAMA_URL` / `OLLAMA_MODEL` | Local Ollama chat |

**LLM provider behavior**

- `retrieval_only` — answer text is the best matching excerpt (no chat model).
- `ollama` — generate Arabic answers from retrieved chunks via Ollama.
- `nvidia` — same via NVIDIA integrate API; requires `LLM_API_KEY`.
- If `SANAD_LLM_PROVIDER` is unset: **`nvidia`** when `LLM_API_KEY` is set, otherwise **`retrieval_only`**.

If the LLM call fails, Sanad falls back to the retrieval excerpt.

Create the database in PostgreSQL (once):

```sql
CREATE DATABASE sanad_rag;
```

## Backend setup

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
# source .venv/bin/activate

pip install -r requirements.txt
pip install -e .

python -m sanad_rag init-db
python -m sanad_rag index
python -m sanad_rag ask "كم عدد ايام إجازة سنوية؟"
python -m sanad_rag eval
```

### CLI commands

| Command | Description |
|---------|-------------|
| `init-db` | Create the Haystack document table; use pgvector when the extension is available |
| `index` | Chunk and embed `data/docs` (`.txt`, `.md`) into PostgreSQL |
| `ask` | Retrieve, optionally generate an answer, print formatted output with source |
| `eval` | Run `eval/questions.json` (retrieval + score gate) and print accuracy |
| `serve` | Start FastAPI on `http://127.0.0.1:8000` |

**Retrieval:** embeddings use **sentence-transformers** (default `intfloat/multilingual-e5-small`) with E5-style `query:` / `passage:` prefixes. A hit must pass **minimum cosine score** (`SANAD_MIN_RETRIEVAL_SCORE`) and a **strong Arabic lexical overlap** check with the chunk text.

## API

With `python -m sanad_rag serve`:

| Method | Path | Body | Response |
|--------|------|------|----------|
| GET | `/api/health` | — | `{ status, database, indexed }` |
| POST | `/api/ask` | `{ "question": "..." }` | `{ source_file, text, formatted }` |
| POST | `/api/index` | — | `{ files, chunks, mode }` — re-index `data/docs` |

`/api/ask` returns **503** if the index is empty or the backend fails (check LLM/Ollama settings). Returns **404** when nothing passes the retrieval gate.

## Frontend

Arabic **RTL** UI on port **4317** (proxies `/api` to the backend):

```bash
cd frontend
npm install
npm run dev
```

Open [http://127.0.0.1:4317](http://127.0.0.1:4317). Run the API on port **8000** in another terminal.

**Windows:** from the repo root, `.\scripts\dev.ps1` starts the API (if port 8000 is free) and the Vite dev server. If you see `winerror 10048` on `serve`, something is already bound to 8000 — use that API or stop the other process before starting a second server.

Production build:

```bash
cd frontend
npm run build
```

## Tests

Requires a working `DATABASE_URL` (or `TEST_DATABASE_URL`):

```bash
python -m unittest discover -s tests -v
```

If PostgreSQL is not configured, tests are skipped with a clear message.

## Project layout

| Path | Purpose |
|------|---------|
| `src/sanad_rag/` | Package: Haystack pipelines, indexing, CLI, FastAPI |
| `frontend/` | React + Vite + Tailwind UI |
| `data/docs/` | Sample Arabic policy documents |
| `eval/questions.json` | Evaluation questions and expected files |

## Out of scope (for now)

- Docker Compose, Celery, multi-tenant auth
- Hosted vector DBs separate from PostgreSQL

## Author

- GitHub: [github.com/Arafat-Thabet](https://github.com/Arafat-Thabet)
- Website: [arafat-thabet.github.io](https://arafat-thabet.github.io/)

## Keywords

Terms people search for when looking for a repo like this (also useful as [GitHub repository topics](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics)):

`arabic-rag` `sanad` `sanad-rag` `rag-arabic` `arabic-question-answering` `retrieval-augmented-generation` `local-rag` `haystack` `haystack-ai` `pgvector` `postgresql-rag` `fastapi` `sentence-transformers` `multilingual-e5` `semantic-search` `document-qa` `ollama` `nvidia-nim` `arabic-nlp` `rtl` `react` `vite` `tailwind` `corporate-policy` `hr-documents` `arabic-chatbot` `embedding-search` `retrieval-only`