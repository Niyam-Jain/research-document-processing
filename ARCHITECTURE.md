# Research Document Processing & Semantic Search Pipeline - Architecture

## System Overview

Enterprise-grade platform for processing large research documents (1000+ pages), creating a semantic knowledge base, and enabling intelligent querying with RAG-based chat interface.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND (Next.js)                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │
│  │  Upload  │  │ Library  │  │  Search  │  │   Chat   │        │
│  │  Page    │  │   View   │  │   UI     │  │  (RAG)   │        │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │
│                                                                   │
│  ┌──────────┐  ┌──────────────────────────────────────┐        │
│  │Document  │  │  Summaries & Analysis                │        │
│  │ Details  │  │  (Cross-paper, Last-doc)             │        │
│  └──────────┘  └──────────────────────────────────────┘        │
└───────────────────────────────┬─────────────────────────────────┘
                                │ REST API
                    ┌───────────▼────────────┐
                    │   FastAPI Backend      │
                    │                        │
                    │  ┌──────────────────┐  │
                    │  │  API Routes      │  │
                    │  │  - /upload       │  │
                    │  │  - /documents    │  │
                    │  │  - /search       │  │
                    │  │  - /chat         │  │
                    │  │  - /summarize    │  │
                    │  │  - /analyze      │  │
                    │  └──────────────────┘  │
                    │                        │
                    │  ┌──────────────────┐  │
                    │  │  Services Layer  │  │
                    │  │  - Ingestion     │  │
                    │  │  - Retrieval     │  │
                    │  │  - RAG Engine    │  │
                    │  │  - Summarization │  │
                    │  └──────────────────┘  │
                    └────────┬───────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼────────┐  ┌────────▼────────┐  ┌──────▼──────┐
│  PostgreSQL    │  │  Redis          │  │  FAISS      │
│                │  │                 │  │  Vector     │
│  - documents   │  │  - Task Queue   │  │  Store      │
│  - chunks      │  │  - Cache        │  │             │
│  - sections    │  │  - Locks        │  │  Persistent │
│  - jobs        │  │                 │  │  Embeddings │
│  - summaries   │  │                 │  │             │
└────────────────┘  └─────────────────┘  └─────────────┘
                             │
                    ┌────────▼────────┐
                    │  Celery Worker  │
                    │                 │
                    │  Background:    │
                    │  - PDF Parse    │
                    │  - Chunking     │
                    │  - Embeddings   │
                    │  - Structure    │
                    │    Detection    │
                    └─────────────────┘
```

## Core Components

### 1. Frontend (Next.js + React + TypeScript)

**Pages:**
- `/upload` - PDF upload with drag-drop, progress tracking
- `/library` - Document grid/list with filters and status badges
- `/documents/[id]` - Document details, sections, metadata
- `/search` - Semantic search with advanced filters
- `/chat` - RAG chat interface with citations
- `/summaries` - Cross-paper and last-document analysis

**Key Features:**
- Real-time progress updates (WebSocket or polling)
- Citation preview with chunk text
- Document viewer integration
- Filter builder for semantic search

### 2. Backend (FastAPI + Python)

**API Layer:**
```
/api/v1/
  ├── upload/           POST - Upload PDFs
  ├── documents/        GET - List documents
  │   └── {id}/         GET - Document details
  │       ├── chunks/   GET - Paginated chunks
  │       └── sections/ GET - Section hierarchy
  ├── jobs/             GET - List ingestion jobs
  │   └── {id}/         GET - Job status
  ├── search/           POST - Semantic search
  ├── chat/             POST - RAG chat
  ├── summarize/
  │   ├── document/     POST - Single doc summary
  │   └── cross/        POST - Cross-paper summary
  └── analyze/
      └── last-document/ POST - Novelty analysis
```

**Services Layer:**
- `IngestionService` - Orchestrates PDF processing
- `ChunkingService` - Hierarchical text chunking
- `EmbeddingService` - Generate embeddings (configurable)
- `VectorStoreService` - FAISS operations
- `RetrievalService` - Semantic search with metadata filtering
- `RAGService` - LLM-based question answering
- `SummarizationService` - Document and cross-paper summaries
- `AnalysisService` - Last-document novelty detection

### 3. Database Schema (PostgreSQL)

```sql
-- Documents table
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    filename VARCHAR(512) NOT NULL,
    title VARCHAR(512),
    authors TEXT[],
    year INTEGER,
    domain VARCHAR(255),
    tags TEXT[],
    num_pages INTEGER,
    file_path VARCHAR(1024),
    file_size BIGINT,
    status VARCHAR(50), -- 'queued', 'processing', 'completed', 'failed'
    uploaded_at TIMESTAMP DEFAULT NOW(),
    processed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Sections table (hierarchical structure)
CREATE TABLE sections (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    parent_section_id UUID REFERENCES sections(id),
    section_path VARCHAR(512), -- e.g., "1.2.3"
    title VARCHAR(512),
    level INTEGER, -- 1 = top level, 2 = subsection, etc.
    page_start INTEGER,
    page_end INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Chunks table
CREATE TABLE chunks (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    section_id UUID REFERENCES sections(id),
    section_path VARCHAR(512),
    section_title VARCHAR(512),
    chunk_index INTEGER,
    page_start INTEGER,
    page_end INTEGER,
    text TEXT NOT NULL,
    token_count INTEGER,
    char_count INTEGER,
    embedding_id VARCHAR(255), -- reference to vector store
    metadata JSONB, -- additional metadata
    created_at TIMESTAMP DEFAULT NOW()
);

-- Ingestion jobs table
CREATE TABLE ingestion_jobs (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    status VARCHAR(50), -- 'pending', 'processing', 'completed', 'failed'
    progress FLOAT, -- 0.0 to 1.0
    current_step VARCHAR(255),
    total_steps INTEGER,
    completed_steps INTEGER,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Summaries table
CREATE TABLE summaries (
    id UUID PRIMARY KEY,
    summary_type VARCHAR(50), -- 'document', 'cross_paper', 'last_document'
    document_ids UUID[], -- array of document IDs
    title VARCHAR(512),
    summary_text TEXT,
    key_findings TEXT[],
    metadata JSONB,
    created_by VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Query logs (optional, for analytics)
CREATE TABLE query_logs (
    id UUID PRIMARY KEY,
    query_text TEXT,
    query_type VARCHAR(50), -- 'search', 'chat', 'summarize'
    filters JSONB,
    num_results INTEGER,
    response_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_uploaded_at ON documents(uploaded_at);
CREATE INDEX idx_chunks_document_id ON chunks(document_id);
CREATE INDEX idx_chunks_embedding_id ON chunks(embedding_id);
CREATE INDEX idx_sections_document_id ON sections(document_id);
CREATE INDEX idx_jobs_document_id ON ingestion_jobs(document_id);
CREATE INDEX idx_jobs_status ON ingestion_jobs(status);
```

### 4. Vector Store (FAISS)

**Structure:**
- Index type: IndexFlatIP (inner product) or IndexHNSWFlat (faster, approximate)
- Persistence: Save/load index to disk
- Metadata mapping: chunk_id → embedding_id stored in DB

**Operations:**
- `add_embeddings(chunk_ids, embeddings)` - Batch insert
- `search(query_embedding, k, filters)` - Similarity search with metadata filtering
- `delete_by_document(document_id)` - Remove document embeddings
- `persist()` - Save index to disk
- `load()` - Load index from disk

### 5. Celery Workers

**Tasks:**
- `process_document(document_id)` - Main ingestion task
  - Extract text from PDF (batched by pages)
  - Detect document structure
  - Create sections
  - Generate chunks
  - Compute embeddings
  - Store in vector store
  - Update job progress

- `generate_summary(document_id, summary_type)` - Summarization tasks
- `analyze_last_document(document_id)` - Novelty detection

**Configuration:**
- Concurrency: 2-4 workers
- Task timeout: 1 hour for large documents
- Retry policy: 3 retries with exponential backoff

## Data Flow

### Ingestion Pipeline

```
1. User uploads PDF
   ↓
2. Create document record (status: 'queued')
   ↓
3. Create ingestion job
   ↓
4. Queue Celery task: process_document(document_id)
   ↓
5. Worker picks up task:
   a. Extract text page-by-page (batches of 10-25 pages)
   b. Detect structure (headings, sections)
   c. Build section hierarchy
   d. Generate hierarchical chunks (800-1200 tokens, 200 token overlap)
   e. Compute embeddings for each chunk
   f. Store chunks in DB
   g. Add embeddings to FAISS index
   h. Update job progress after each batch
   i. Persist FAISS index
   ↓
6. Mark document as 'completed'
   ↓
7. Document ready for search/chat
```

### RAG Query Flow

```
1. User asks question in chat
   ↓
2. Embed query text
   ↓
3. Search FAISS for top-k similar chunks (k=10-20)
   ↓
4. Apply metadata filters (document, section, date, tags)
   ↓
5. Retrieve chunk details from DB (text, citations)
   ↓
6. Construct LLM prompt:
   - System: "Answer based on provided context, cite sources"
   - Context: Retrieved chunks with metadata
   - Query: User question
   ↓
7. Call LLM API
   ↓
8. Parse response, extract citations
   ↓
9. Return answer + citation list to frontend
```

### Last-Document Analysis Flow

```
1. User requests analysis for newest document
   ↓
2. Get all chunks from newest document
   ↓
3. Get sample of chunks from existing corpus (exclude new doc)
   ↓
4. For each new chunk:
   - Search for similar chunks in existing corpus
   - Calculate novelty score (1 - max_similarity)
   ↓
5. Identify high-novelty chunks (threshold: 0.7)
   ↓
6. Cluster novel chunks by topic/section
   ↓
7. Generate summary of novel findings:
   - "What's new compared to existing research?"
   - Key themes not present in previous papers
   - Unique methodologies or findings
   ↓
8. Return structured analysis with citations
```

## Technology Choices & Rationale

### Backend: FastAPI
- **Why:** Async support, automatic API docs, type safety, fast development
- **Alternatives considered:** Flask (less modern), Django (too heavy)

### Vector Store: FAISS
- **Why:** Fast, production-proven, easy persistence, no external dependencies
- **Alternatives:** ChromaDB (good but adds complexity), Pinecone (requires API key)

### Background Jobs: Celery + Redis
- **Why:** Industry standard, robust, scales well, good monitoring
- **Alternatives:** RQ (simpler but less features), APScheduler (no distributed support)

### PDF Parsing: PyMuPDF (fitz)
- **Why:** Fast, reliable, good text extraction, handles large files
- **Alternatives:** pdfplumber (slower), PyPDF2 (less reliable)

### Embeddings: Sentence Transformers (local) + OpenAI (optional)
- **Why:** Free local embeddings, high quality, configurable to use OpenAI if needed
- **Model:** `all-MiniLM-L6-v2` (fast, good quality) or `all-mpnet-base-v2` (higher quality)

### Frontend: Next.js + React + TypeScript
- **Why:** Modern, SSR support, excellent DX, type safety, routing built-in

## Configuration

### Environment Variables

```env
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/research_docs

# Redis
REDIS_URL=redis://localhost:6379/0

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# Vector Store
VECTOR_STORE_PATH=./data/vector_store
FAISS_INDEX_TYPE=IndexFlatIP  # or IndexHNSWFlat

# Embeddings
EMBEDDING_MODEL=all-MiniLM-L6-v2
EMBEDDING_PROVIDER=local  # or 'openai'
OPENAI_API_KEY=sk-...  # if using OpenAI embeddings

# LLM (for RAG)
LLM_PROVIDER=openai
LLM_MODEL=gpt-4
LLM_API_KEY=sk-...
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=2000

# Chunking
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
MAX_CHUNK_SIZE=1500

# File Storage
UPLOAD_DIR=./data/uploads
MAX_FILE_SIZE=500MB

# API
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=http://localhost:3000

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Scalability Considerations

### Current Design (Single Server)
- Handles: 100s of documents, 1000s of queries/day
- Limitations: Single FAISS instance, limited by RAM

### Future Scaling Options
1. **Horizontal Celery Workers:** Add more worker nodes
2. **Distributed Vector Store:** Migrate to Milvus or Weaviate
3. **Chunk Embeddings Caching:** Cache frequently accessed embeddings
4. **Database Read Replicas:** Separate read/write workloads
5. **CDN for PDFs:** Store files in S3/CloudFlare

## Error Handling & Resilience

- **Ingestion failures:** Jobs marked as 'failed' with error message, can be retried
- **Partial processing:** Progress tracking allows resumption from last completed batch
- **Vector store corruption:** Regular backups, validation on load
- **LLM API failures:** Retry with exponential backoff, fallback to cached results
- **Large file handling:** Stream processing, memory-mapped file access

## Testing Strategy

1. **Unit Tests:**
   - Chunking logic (hierarchy, overlap, token counting)
   - Structure detection algorithms
   - Embedding generation
   - Citation extraction

2. **Integration Tests:**
   - End-to-end ingestion pipeline
   - Search endpoint with filters
   - RAG chat flow

3. **Load Tests:**
   - Concurrent uploads
   - High-frequency queries
   - Large document processing

## Security Considerations

- File upload validation (PDF type, size limits, virus scanning)
- API rate limiting
- Authentication/authorization (future: add JWT)
- Input sanitization for search queries
- Secure storage of API keys
- CORS configuration

## Monitoring & Observability

- API metrics: Request count, latency, error rate
- Job metrics: Queue length, processing time, failure rate
- Vector store metrics: Index size, search latency
- Database metrics: Query performance, connection pool
- Logs: Structured logging with log levels, searchable

## Development Roadmap

**Phase 1 (MVP):**
- Basic ingestion
- Simple chunking
- Vector search
- RAG chat
- Upload UI

**Phase 2:**
- Hierarchical chunking
- Structure detection
- Metadata filtering
- Cross-paper summarization

**Phase 3:**
- Last-document analysis
- Advanced citations
- Document viewer
- Analytics dashboard

**Phase 4:**
- User authentication
- Collaborative features
- API rate limiting
- Production deployment
