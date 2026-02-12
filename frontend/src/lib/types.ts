// Document types
export type DocumentStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface Document {
  id: string;
  filename: string;
  title: string | null;
  authors: string[] | null;
  year: number | null;
  tags: string[] | null;
  uploaded_at: string;
  status: DocumentStatus;
  num_pages: number | null;
  file_hash: string | null;
  chunk_count: number;
}

export interface DocumentListResponse {
  documents: Document[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// Chunk types
export interface Chunk {
  id: string;
  document_id: string;
  chunk_index: number;
  section_path: string | null;
  section_title: string | null;
  page_start: number;
  page_end: number;
  text: string;
  token_count: number;
  created_at: string;
}

export interface ChunkListResponse {
  chunks: Chunk[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// Job types
export type JobStatus = 'queued' | 'processing' | 'completed' | 'failed';

export interface Job {
  id: string;
  document_id: string;
  status: JobStatus;
  progress: number;
  current_step: string | null;
  total_pages: number | null;
  processed_pages: number;
  total_chunks: number | null;
  processed_chunks: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface JobListResponse {
  jobs: Job[];
  total: number;
}

// Search types
export interface SearchFilters {
  document_ids?: string[];
  tags?: string[];
  year_from?: number;
  year_to?: number;
  section_path?: string;
}

export interface SearchRequest {
  query: string;
  top_k?: number;
  filters?: SearchFilters;
  topic_focus?: string;
  include_text?: boolean;
}

export interface SearchResult {
  chunk_id: string;
  document_id: string;
  document_title: string | null;
  document_filename: string;
  section_path: string | null;
  section_title: string | null;
  page_start: number;
  page_end: number;
  text: string | null;
  score: number;
  token_count: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  total_results: number;
  filters_applied: SearchFilters | null;
}

// Chat types
export interface ChatFilters {
  document_ids?: string[];
  tags?: string[];
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  filters?: ChatFilters;
  top_k?: number;
  include_sources?: boolean;
}

export interface Citation {
  chunk_id: string;
  document_id: string;
  document_title: string | null;
  document_filename: string;
  section_path: string | null;
  section_title: string | null;
  page_start: number;
  page_end: number;
  text_preview: string;
  relevance_score: number;
}

export interface ChatResponse {
  message: string;
  conversation_id: string;
  citations: Citation[];
  sources_used: number;
}

// Summary types
export type SummaryType = 'document' | 'cross_paper' | 'last_document';

export interface SummaryCitation {
  document_id: string;
  document_title: string | null;
  section_path: string | null;
  page_start: number;
  page_end: number;
}

export interface SummaryResponse {
  id: string;
  summary_type: SummaryType;
  document_ids: string[];
  content: string;
  citations: SummaryCitation[];
  created_at: string;
}

export interface SummaryRequest {
  document_id: string;
  focus_topics?: string[];
  max_length?: number;
}

export interface CrossPaperSummaryRequest {
  document_ids: string[];
  comparison_aspects?: string[];
  max_length?: number;
}

export interface LastDocumentAnalysisRequest {
  document_id: string;
  compare_to_document_ids?: string[];
  novelty_threshold?: number;
}
