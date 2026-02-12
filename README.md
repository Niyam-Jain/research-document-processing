# Research Document Processing & Semantic Search Pipeline

A large-scale research document processing system with hierarchical chunking, semantic search, and RAG-based Q&A capabilities.

## Features

- **PDF Processing**: Upload and process large PDFs (1000+ pages) with batched extraction
- **Hierarchical Chunking**: Preserve document structure (sections, subsections, paragraphs)
- **Semantic Search**: Query documents using natural language with metadata filtering
- **RAG Chat**: Ask questions and get answers with citations to source documents
- **Document Summaries**: Generate single-document and cross-paper summaries
- **Novelty Analysis**: Identify what's new in the latest document compared to existing corpus
- **Progress Tracking**: Monitor ingestion status with real-time progress updates

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Frontend (Next.js + React)                   │
│   Upload | Library | Search | Chat | Summaries                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                           │
│   Routes → Services → Repositories → Database                   │
└─────────────────────────────────────────────────────────────────┘
         │                    │                     │
         ▼                    ▼                     ▼
    ┌─────────┐      ┌─────────────────┐    ┌──────────────┐
    │  Redis  │ ──── │  Celery Workers │    │  PostgreSQL  │
    └─────────┘      └─────────────────┘    └──────────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │    ChromaDB     │
                     │  (Vector Store) │
                     └─────────────────┘
```

## Tech Stack

### Backend
- **Framework**: FastAPI + Python 3.11
- **Database**: PostgreSQL (SQLite for local dev)
- **ORM**: SQLAlchemy 2.0
- **Background Jobs**: Celery + Redis
- **PDF Processing**: PyMuPDF
- **Embeddings**: SentenceTransformers (local) or OpenAI
- **Vector Store**: ChromaDB
- **LLM**: OpenAI GPT-4 (configurable)

### Frontend
- **Framework**: Next.js 14 + React 18
- **Styling**: Tailwind CSS
- **Icons**: Lucide React

## Quick Start

### Using Docker Compose (Recommended)

1. Clone and configure:
```bash
cd "Research Document Processing"
cp .env.example .env
# Edit .env with your OpenAI API key
```

2. Start all services:
```bash
docker-compose up -d
```

3. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Local Development

#### Backend Setup

1. Create virtual environment:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. Configure environment:
```bash
cp ../.env.example .env
# Edit .env - for local dev, you can use SQLite:
# DATABASE_URL=sqlite:///./research_docs.db
```

3. Start Redis (required for Celery):
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

4. Initialize database:
```bash
python -c "from app.database import init_db; init_db()"
```

5. Start the API server:
```bash
uvicorn app.main:app --reload
```

6. Start Celery worker (in another terminal):
```bash
celery -A app.workers.celery_app worker --loglevel=info
```

#### Frontend Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Start development server:
```bash
npm run dev
```

3. Access at http://localhost:3000

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/documents/upload` | Upload PDF document |
| GET | `/api/v1/documents` | List documents |
| GET | `/api/v1/documents/{id}` | Get document details |
| DELETE | `/api/v1/documents/{id}` | Delete document |
| GET | `/api/v1/documents/{id}/chunks` | Get document chunks |
| GET | `/api/v1/jobs` | List ingestion jobs |
| GET | `/api/v1/jobs/{id}` | Get job status |
| POST | `/api/v1/search` | Semantic search |
| POST | `/api/v1/chat` | RAG chat |
| POST | `/api/v1/summarize/document` | Single document summary |
| POST | `/api/v1/summarize/cross` | Cross-paper summary |
| POST | `/api/v1/summarize/analyze/last-document` | Novelty analysis |

## Configuration

Key environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://...` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `EMBEDDING_PROVIDER` | `local` or `openai` | `local` |
| `EMBEDDING_MODEL` | Model name | `all-MiniLM-L6-v2` |
| `OPENAI_API_KEY` | OpenAI API key | Required for OpenAI |
| `LLM_MODEL` | LLM model for RAG | `gpt-4o-mini` |
| `CHUNK_SIZE` | Target tokens per chunk | `1000` |
| `CHUNK_OVERLAP` | Overlap tokens | `200` |

## Testing

```bash
cd backend
pytest tests/ -v
```

## Project Structure

```
research-document-pipeline/
├── backend/
│   ├── app/
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── repositories/    # Data access layer
│   │   ├── services/        # Business logic
│   │   ├── routes/          # API endpoints
│   │   ├── workers/         # Celery tasks
│   │   ├── config.py        # Settings
│   │   ├── database.py      # DB setup
│   │   └── main.py          # FastAPI app
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/             # Next.js pages
│       ├── components/      # React components
│       ├── lib/             # API client & types
│       └── hooks/           # Custom hooks
├── docker-compose.yml
├── .env.example
└── README.md
```

## Usage Examples

### Upload a Document

```bash
curl -X POST "http://localhost:8000/api/v1/documents/upload" \
  -F "file=@research_paper.pdf" \
  -F "title=My Research Paper" \
  -F "authors=John Doe, Jane Smith" \
  -F "tags=machine-learning,nlp"
```

### Search Documents

```bash
curl -X POST "http://localhost:8000/api/v1/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What methods are used for text classification?",
    "top_k": 10,
    "filters": {
      "tags": ["nlp"]
    }
  }'
```

### Chat with RAG

```bash
curl -X POST "http://localhost:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Summarize the main findings about neural networks",
    "top_k": 10
  }'
```

## Design Decisions

1. **ChromaDB over FAISS**: Built-in persistence, metadata filtering, simpler API
2. **Hierarchical Chunking**: Preserves document structure for better context
3. **Celery for Background Jobs**: Production-ready, supports retries and progress tracking
4. **Configurable Embeddings**: Switch between local (free) and OpenAI (higher quality)
5. **Resumable Processing**: Failed jobs can be retried without re-processing

## Limitations & Future Improvements

- No OCR support (assumes text-based PDFs)
- No authentication (add for production)
- Local file storage only (add S3 for scalability)
- Single-tenant design (add multi-tenancy for SaaS)
- No conversation history persistence (add for chat continuity)

## License

MIT License
