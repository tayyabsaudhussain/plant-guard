# 🌿 Plant Guard

AI-based plant disease detection. Upload or photograph a tomato, potato or bell pepper
leaf; a fine-tuned CNN says whether it is healthy or which of 12 diseases it likely has,
and an AI assistant explains what to do, citing a knowledge base.

> Semester project, Application of ICT, Department of Electrical Engineering, ITU (2026).

**Live app:** _add Vercel URL_ · **API docs:** _add Render URL_/docs

## Features

| | |
|---|---|
| 🔐 Accounts | Sign up / log in (JWT), user and admin roles |
| 📷 Scan | Upload or use the phone camera; image checks reject non-images and non-leaves |
| 🧠 Classifier | EfficientNet-B0 fine-tuned on PlantVillage (15 classes), served with ONNX Runtime |
| 🤖 Scan agent | classify → confidence check → retrieve → advise, with every step timed and shown |
| 📚 RAG | Disease sheets + guides chunked, embedded (MiniLM) and searched in pgvector; Claude answers with citations |
| 💬 Plant Doctor | Chat about plant diseases, answers grounded in the knowledge base |
| 🕘 History | Every scan saved per user; view or delete |
| 🛠 Admin | Edit disease info, upload PDFs/notes to the knowledge base, usage stats |
| 📈 Traces | Langfuse traces + JSON logs with a `trace_id` per scan and chat |

## Repository layout

```
backend/    FastAPI app, tests, Dockerfile, seed data (diseases + knowledge base)
frontend/   React (Vite + Tailwind) app
ml/         Dataset preparation, training, evaluation, ONNX export
docs/       Architecture, database, API, deployment
```

## Run it locally

**Backend** (Python 3.12+):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # fill in JWT_SECRET, ANTHROPIC_API_KEY, ADMIN_EMAIL/PASSWORD
python -m app.seed            # diseases, knowledge base, admin account
uvicorn app.main:app --reload # http://localhost:8000/docs
```

Without a trained model in `backend/models/`, scans return 503. See `ml/README.md`.
Without an Anthropic key, advice falls back to the stored disease sheet.

**Frontend** (Node 20+):

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

**Full stack with PostgreSQL + pgvector:** `docker compose up --build`

**Tests:** `cd backend && pytest` (uses SQLite and fakes for the model, embeddings and LLM).

## Documentation

- [System design](docs/architecture.md): components, scan workflow, RAG pipeline, security
- [Database](docs/database.md): ER diagram
- [API](docs/api.md): endpoints
- [Deployment](docs/deployment.md): Neon + Render + Vercel
- [Model training](ml/README.md): data, training, evaluation, results

## Model results

_Fill in after training: test accuracy, macro-F1, real-photo accuracy, confusion matrix
(`backend/models/confusion_matrix_test.png`)._

## Team

| Member | Main responsibility |
|---|---|
| _name_ | ML model, RAG, agent, tracing |
| _name_ | Backend API, database, frontend, deployment |

## Disclaimer

Plant Guard is a student project and gives a preliminary screening only. Confirm any
diagnosis with an agricultural extension officer before treating crops.
