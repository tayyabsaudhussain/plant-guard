# Deployment (all free tiers)

| Part | Service |
|---|---|
| Database | Neon (PostgreSQL with pgvector) |
| API | Render web service (Docker), from `render.yaml` |
| Frontend | Vercel |
| Traces | Langfuse Cloud |

## 1. Database: Neon
1. Create a project at neon.tech. Copy the connection string (`postgresql://...?sslmode=require`).
2. Nothing else: the API runs `CREATE EXTENSION vector` and creates tables on startup.

## 2. API: Render
1. New → Blueprint → pick the GitHub repo. Render reads `render.yaml`.
2. Fill the secret values: `DATABASE_URL` (Neon), `CORS_ORIGINS` (your Vercel URL),
   `ANTHROPIC_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `ADMIN_EMAIL`,
   `ADMIN_PASSWORD`.
3. Make sure `backend/models/plant_guard.onnx` and `labels.json` are committed before deploying.
4. Check `https://<name>.onrender.com/api/health` shows `"model_loaded": true`.

Free-tier notes:
- The service sleeps after ~15 minutes idle; the first request then takes ~1 minute.
  Open the site a few minutes before a demo.
- The disk is wiped on each deploy, so uploaded images disappear (scan records stay in
  Neon). For permanent images, move `save_upload` to Supabase Storage or Cloudinary.

## 3. Frontend: Vercel
1. New Project → import the repo → Root Directory `frontend` (framework: Vite).
2. Environment variable `VITE_API_URL` = your Render URL (no trailing slash).
3. Deploy, then put the Vercel URL into Render's `CORS_ORIGINS`.

## 4. CI
`.github/workflows/ci.yml` runs on every push: backend lint + tests, frontend build,
Docker build. Render and Vercel redeploy automatically on pushes to `main`.
