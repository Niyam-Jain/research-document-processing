# Project Folder Structure

```
research-document-processing/
│
├── ARCHITECTURE.md          # System architecture documentation
├── README.md                # Project overview and quick start
├── docker-compose.yml       # Docker services configuration
├── .env.example            # Environment variables template
│
├── backend/                # Python backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py        # FastAPI application entry point
│   │   ├── config.py      # Configuration management
│   │   │
│   │   ├── api/           # API route handlers
│   │   │   ├── __init__.py
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── documents.py    # Document endpoints
│   │   │   │   ├── upload.py       # File upload endpoints
│   │   │   │   ├── search.py       # Semantic search endpoints
│   │   │   │   ├── chat.py         # RAG chat endpoints
│   │   │   │   ├── summarize.py    # Summarization endpoints
│   │   │   │   ├── analyze.py      # Analysis endpoints
│   │   │   │   └── jobs.py         # Job status endpoints
│   │   │   └── deps.py             # Dependency injection
│   │   │
│   │   ├── core/          # Core utilities
│   │   │   ├── __init__.py
│   │   │   ├── database.py         # Database setup
│   │   │   ├── celery_app.py       # Celery configuration
│   │   │   ├── redis_client.py     # Redis connection
│   │   │   └── security.py         # Security utilities
│   │   │
│   │   ├── models/        # SQLAlchemy ORM models
│   │   │   ├── __init__.py
│   │   │   ├── document.py
│   │   │   ├── section.py
│   │   │   ├── chunk.py
│   │   │   ├── job.py
│   │   │   ├── summary.py
│   │   │   └── query_log.py
│   │   │
│   │   ├── schemas/       # Pydantic schemas for API
│   │   │   ├── __init__.py
│   │   │   ├── document.py
│   │   │   ├── chunk.py
│   │   │   ├── search.py
│   │   │   ├── chat.py
│   │   │   ├── summary.py
│   │   │   └── job.py
│   │   │
│   │   ├── services/      # Business logic
│   │   │   ├── __init__.py
│   │   │   ├── ingestion_service.py      # PDF processing orchestration
│   │   │   ├── pdf_service.py            # PDF text extraction
│   │   │   ├── chunking_service.py       # Hierarchical chunking
│   │   │   ├── structure_detection.py    # Document structure analysis
│   │   │   ├── embedding_service.py      # Embedding generation
│   │   │   ├── vector_store_service.py   # FAISS operations
│   │   │   ├── retrieval_service.py      # Semantic search
│   │   │   ├── rag_service.py            # RAG chat
│   │   │   ├── summarization_service.py  # Document summaries
│   │   │   └── analysis_service.py       # Last-doc analysis
│   │   │
│   │   ├── repositories/  # Data access layer
│   │   │   ├── __init__.py
│   │   │   ├── document_repo.py
│   │   │   ├── chunk_repo.py
│   │   │   ├── section_repo.py
│   │   │   ├── job_repo.py
│   │   │   └── summary_repo.py
│   │   │
│   │   ├── workers/       # Celery tasks
│   │   │   ├── __init__.py
│   │   │   ├── ingestion_tasks.py        # PDF processing tasks
│   │   │   ├── embedding_tasks.py        # Batch embedding tasks
│   │   │   └── analysis_tasks.py         # Summarization tasks
│   │   │
│   │   └── utils/         # Utility functions
│   │       ├── __init__.py
│   │       ├── text_utils.py             # Text processing
│   │       ├── file_utils.py             # File handling
│   │       ├── logging_config.py         # Logging setup
│   │       └── validators.py             # Input validation
│   │
│   ├── tests/             # Unit and integration tests
│   │   ├── __init__.py
│   │   ├── test_chunking.py
│   │   ├── test_search.py
│   │   ├── test_rag.py
│   │   └── test_ingestion.py
│   │
│   ├── data/              # Local data storage
│   │   ├── uploads/       # Uploaded PDF files
│   │   └── vector_store/  # FAISS index files
│   │
│   ├── requirements.txt   # Python dependencies
│   ├── pyproject.toml    # Poetry configuration (optional)
│   └── Dockerfile        # Backend Docker image
│
├── frontend/              # Next.js frontend
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Layout.tsx
│   │   │   ├── Header.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── Footer.tsx
│   │   │
│   │   ├── documents/
│   │   │   ├── DocumentCard.tsx
│   │   │   ├── DocumentList.tsx
│   │   │   ├── DocumentDetails.tsx
│   │   │   ├── UploadZone.tsx
│   │   │   └── IngestionProgress.tsx
│   │   │
│   │   ├── search/
│   │   │   ├── SearchBar.tsx
│   │   │   ├── SearchFilters.tsx
│   │   │   ├── SearchResults.tsx
│   │   │   └── ChunkPreview.tsx
│   │   │
│   │   ├── chat/
│   │   │   ├── ChatInterface.tsx
│   │   │   ├── MessageList.tsx
│   │   │   ├── CitationCard.tsx
│   │   │   └── InputBox.tsx
│   │   │
│   │   ├── summaries/
│   │   │   ├── SummaryCard.tsx
│   │   │   ├── CrossPaperSummary.tsx
│   │   │   ├── LastDocAnalysis.tsx
│   │   │   └── SummaryGenerator.tsx
│   │   │
│   │   └── common/
│   │       ├── Button.tsx
│   │       ├── Card.tsx
│   │       ├── Badge.tsx
│   │       ├── Spinner.tsx
│   │       └── Modal.tsx
│   │
│   ├── pages/
│   │   ├── _app.tsx
│   │   ├── _document.tsx
│   │   ├── index.tsx               # Upload page
│   │   ├── library.tsx             # Document library
│   │   ├── documents/
│   │   │   └── [id].tsx            # Document details
│   │   ├── search.tsx              # Semantic search
│   │   ├── chat.tsx                # RAG chat
│   │   └── summaries.tsx           # Summaries & analysis
│   │
│   ├── lib/               # Utility libraries
│   │   ├── api.ts                  # API client
│   │   ├── types.ts                # TypeScript types
│   │   ├── hooks/
│   │   │   ├── useDocuments.ts
│   │   │   ├── useSearch.ts
│   │   │   ├── useChat.ts
│   │   │   └── useUpload.ts
│   │   └── utils/
│   │       ├── formatters.ts
│   │       └── validators.ts
│   │
│   ├── styles/
│   │   ├── globals.css
│   │   └── components/
│   │
│   ├── public/
│   │   ├── icons/
│   │   └── images/
│   │
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.js
│   └── Dockerfile
│
├── docker/                # Docker configurations
│   ├── postgres/
│   │   └── init.sql      # Database initialization
│   └── nginx/
│       └── nginx.conf    # Reverse proxy config (optional)
│
├── scripts/              # Utility scripts
│   ├── init_db.py       # Initialize database
│   ├── seed_demo.py     # Load demo data
│   ├── backup_vector_store.sh
│   └── run_tests.sh
│
└── docs/                # Additional documentation
    ├── API.md           # API documentation
    ├── DEPLOYMENT.md    # Deployment guide
    └── DEVELOPMENT.md   # Development guide
```

## Key Files Purpose

### Backend

- **main.py**: FastAPI app initialization, middleware, route registration
- **config.py**: Centralized configuration using pydantic BaseSettings
- **models/**: SQLAlchemy ORM models defining database schema
- **schemas/**: Pydantic models for request/response validation
- **services/**: Business logic layer, isolated from API and data layers
- **repositories/**: Data access patterns, database queries
- **workers/**: Celery tasks for background processing
- **api/v1/**: REST API endpoints organized by resource

### Frontend

- **pages/**: Next.js pages with file-based routing
- **components/**: Reusable React components
- **lib/api.ts**: Centralized API client with type-safe methods
- **lib/types.ts**: Shared TypeScript interfaces matching backend schemas
- **lib/hooks/**: Custom React hooks for data fetching and state

### Infrastructure

- **docker-compose.yml**: Local development stack (Postgres, Redis, backend, frontend)
- **.env.example**: Template for required environment variables
- **scripts/**: Database initialization, seeding, backup scripts

## Development Workflow

1. **Backend Development:**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

2. **Celery Worker:**
   ```bash
   cd backend
   celery -A app.workers worker --loglevel=info
   ```

3. **Frontend Development:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

4. **Full Stack (Docker):**
   ```bash
   docker-compose up --build
   ```

## Module Dependencies

```
API Layer → Services Layer → Repositories → Models
                ↓
            Workers (Celery)
                ↓
            External Services (Vector Store, LLM)
```

## Testing Structure

```
backend/tests/
├── unit/
│   ├── test_chunking_service.py
│   ├── test_structure_detection.py
│   └── test_embedding_service.py
├── integration/
│   ├── test_ingestion_pipeline.py
│   ├── test_search_endpoint.py
│   └── test_rag_flow.py
└── fixtures/
    └── sample_pdfs/
```

## Data Flow

```
Upload PDF → API → Save File → Queue Job → Worker
                                              ↓
                                    Extract Text
                                              ↓
                                    Detect Structure
                                              ↓
                                    Generate Chunks
                                              ↓
                                    Create Embeddings
                                              ↓
                    ┌─────────────────────────┴─────────────────────────┐
                    ↓                                                   ↓
            Store in Database                                  Store in FAISS
                    ↓                                                   ↓
            Document Ready ← ───────────────────────────────────────────┘
                    ↓
        Available for Search/Chat/Analysis
```
