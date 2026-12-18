# Plant Guard: system design

## Components

```mermaid
flowchart LR
    U[User / Admin<br/>browser or phone] -->|HTTPS + JWT| FE[React app<br/>Vercel]
    FE -->|REST /api| API[FastAPI<br/>Render, Docker]
    API --> CLS[CNN classifier<br/>EfficientNet-B0, ONNX]
    API --> EMB[Embeddings<br/>all-MiniLM-L6-v2]
    API --> DB[(PostgreSQL + pgvector<br/>Neon)]
    API --> LLM[Claude API]
    API --> LF[Langfuse traces]
    API --> FS[Uploaded images]
```

| Layer | Technology | Why |
|---|---|---|
| Frontend | React 19, Vite, Tailwind | Fast to build, responsive on phones |
| Backend | FastAPI (Python) | Same language as the ML code; automatic API docs at `/docs` |
| Auth | JWT bearer tokens, bcrypt password hashes, `user` / `admin` roles | Stateless, simple |
| Database | PostgreSQL with pgvector | App data and vector search in one database |
| Classifier | EfficientNet-B0, fine-tuned, exported to ONNX | Small (~16 MB) and fast on a CPU server |
| Embeddings | fastembed `all-MiniLM-L6-v2` (384-d) | Runs locally, no API cost |
| LLM | Claude (`CLAUDE_MODEL`, default `claude-opus-5-5`) | Writes grounded advice and chat answers with citations |
| Tracing | Langfuse + JSON logs with a `trace_id` per run | Shows every step of each scan/chat |

## Scan workflow (agent)

`backend/app/services/agent.py`

```mermaid
flowchart TD
    A[Upload] --> V{Valid image?<br/>type, size, leaf colours}
    V -- no --> R1[400: user-facing reason]
    V -- yes --> C[Classify: top-3 classes + confidence]
    C --> G{Confidence ≥ 60%<br/>and not 'not_leaf'?}
    G -- no --> R2[Ask for a better photo,<br/>show candidates]
    G -- yes --> H{Healthy class?}
    H -- yes --> R3[Healthy + care tips]
    H -- no --> S[Retrieve top-k passages<br/>from pgvector]
    S --> L[Claude writes advice<br/>citing passages]
    L -- API down --> F[Fall back to stored<br/>disease sheet]
    L --> OUT[Save prediction + steps + trace_id]
    F --> OUT
```

Every step is timed and saved with the prediction, and shown on the result page under
"How this result was made".

## RAG pipeline

1. **Ingest** (`rag.ingest_document`): text from the disease table, Markdown files in
   `backend/data/kb/`, and PDFs/Markdown uploaded by an admin are split into ~900-character
   chunks with overlap (`chunking.py`), embedded, and stored in `kb_chunks.embedding`
   (`vector(384)`).
2. **Retrieve** (`rag.search`): the question is embedded and the nearest chunks are found
   by cosine distance (`<=>` in pgvector).
3. **Generate**: Claude gets the passages as numbered references and is told to answer
   only from them and cite `[n]`. Sources are returned to the UI.

Editing a disease in the admin panel re-embeds its sheet, so answers stay in step.

## Security

- Passwords hashed with bcrypt; JWTs signed with `JWT_SECRET` and expire after 24 h.
- Users can only read or delete their own scans and chats (404 otherwise); admin routes
  require the `admin` role.
- Uploads: type, size (5 MB) and content checked; images are re-encoded on save, which
  strips metadata such as GPS location; file names are random.
- Secrets come from environment variables, never from the repository.
