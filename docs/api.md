# API

Interactive docs (try every endpoint): `http://localhost:8000/docs` locally, or
`https://<your-api>.onrender.com/docs` once deployed.

Send `Authorization: Bearer <access_token>` on every route except the public ones.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/health` | public | Status, whether the model is loaded |
| POST | `/api/auth/register` | public | Create account → token |
| POST | `/api/auth/login` | public | Log in → token |
| GET | `/api/auth/me` | user | Current user |
| POST | `/api/predict` | user | Upload leaf image (multipart `file`) → prediction, advice, sources, steps |
| GET | `/api/history` | user | Your past scans |
| GET | `/api/history/{id}` | user | One scan in full |
| DELETE | `/api/history/{id}` | user | Delete a scan |
| POST | `/api/chat` | user | `{question, session_id?}` → RAG answer with sources |
| GET | `/api/chat/sessions` | user | Your chats |
| GET | `/api/chat/sessions/{id}` | user | Messages in a chat |
| DELETE | `/api/chat/sessions/{id}` | user | Delete a chat |
| GET | `/api/diseases` | public | Disease library (`?crop=Tomato`) |
| GET | `/api/diseases/{id}` | public | One disease |
| POST/PUT/DELETE | `/api/admin/diseases[/{id}]` | admin | Manage disease info (re-embeds it) |
| GET/POST | `/api/admin/kb/documents` | admin | List / upload PDF, MD, TXT to the knowledge base |
| DELETE | `/api/admin/kb/documents/{id}` | admin | Remove a document |
| GET | `/api/admin/users` | admin | All users |
| GET | `/api/admin/stats` | admin | Counts and predictions per class |

Errors are JSON: `{"detail": "message"}` with 400 (bad upload), 401 (not logged in),
403 (not admin), 404 (not found or not yours), 409 (duplicate), 422 (invalid fields),
503 (model files missing).
