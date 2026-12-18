# Database schema

Defined in `backend/app/models.py`. Tables are created on startup.

```mermaid
erDiagram
    users ||--o{ predictions : makes
    users ||--o{ chat_sessions : owns
    chat_sessions ||--o{ chat_messages : contains
    diseases ||--o{ predictions : "predicted as"
    kb_documents ||--o{ kb_chunks : "split into"

    users {
        int id PK
        string email UK
        string full_name
        string password_hash
        string role "user | admin"
        datetime created_at
    }
    diseases {
        int id PK
        string label UK "model class name"
        string crop
        string name
        bool is_healthy
        text description
        text symptoms
        text prevention
        text treatment
    }
    predictions {
        int id PK
        int user_id FK
        int disease_id FK
        string image_path
        bytes image_data "JPEG, max 1024 px"
        string label
        float confidence
        json top_k
        string status "ok | healthy | low_confidence"
        text advice
        json sources
        json steps
        string trace_id
        int latency_ms
    }
    kb_documents {
        int id PK
        string title
        string source
        string disease_label
    }
    kb_chunks {
        int id PK
        int document_id FK
        int chunk_index
        text content
        vector embedding "vector(384)"
    }
    chat_sessions {
        int id PK
        int user_id FK
        string title
    }
    chat_messages {
        int id PK
        int session_id FK
        string role
        text content
        json sources
        string trace_id
    }
```
