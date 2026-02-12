import {
  Document,
  DocumentListResponse,
  ChunkListResponse,
  Job,
  JobListResponse,
  SearchRequest,
  SearchResponse,
  ChatRequest,
  ChatResponse,
  SummaryRequest,
  CrossPaperSummaryRequest,
  LastDocumentAnalysisRequest,
  SummaryResponse,
} from './types';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new ApiError(response.status, error.detail || 'Request failed');
  }
  return response.json();
}

// Documents API
export async function uploadDocument(
  file: File,
  metadata?: {
    title?: string;
    authors?: string;
    year?: number;
    tags?: string;
  }
): Promise<Document> {
  const formData = new FormData();
  formData.append('file', file);
  if (metadata?.title) formData.append('title', metadata.title);
  if (metadata?.authors) formData.append('authors', metadata.authors);
  if (metadata?.year) formData.append('year', metadata.year.toString());
  if (metadata?.tags) formData.append('tags', metadata.tags);

  const response = await fetch(`${API_URL}/documents/upload`, {
    method: 'POST',
    body: formData,
  });
  return handleResponse<Document>(response);
}

export async function getDocuments(
  page = 1,
  pageSize = 20,
  status?: string
): Promise<DocumentListResponse> {
  const params = new URLSearchParams({
    page: page.toString(),
    page_size: pageSize.toString(),
  });
  if (status) params.append('status', status);

  const response = await fetch(`${API_URL}/documents?${params}`);
  return handleResponse<DocumentListResponse>(response);
}

export async function getDocument(id: string): Promise<Document> {
  const response = await fetch(`${API_URL}/documents/${id}`);
  return handleResponse<Document>(response);
}

export async function deleteDocument(id: string): Promise<void> {
  const response = await fetch(`${API_URL}/documents/${id}`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new ApiError(response.status, error.detail);
  }
}

export async function getDocumentChunks(
  documentId: string,
  page = 1,
  pageSize = 50
): Promise<ChunkListResponse> {
  const params = new URLSearchParams({
    page: page.toString(),
    page_size: pageSize.toString(),
  });
  const response = await fetch(`${API_URL}/documents/${documentId}/chunks?${params}`);
  return handleResponse<ChunkListResponse>(response);
}

// Jobs API
export async function getJobs(status?: string, limit = 100): Promise<JobListResponse> {
  const params = new URLSearchParams({ limit: limit.toString() });
  if (status) params.append('status', status);

  const response = await fetch(`${API_URL}/jobs?${params}`);
  return handleResponse<JobListResponse>(response);
}

export async function getJob(id: string): Promise<Job> {
  const response = await fetch(`${API_URL}/jobs/${id}`);
  return handleResponse<Job>(response);
}

export async function getDocumentJobs(documentId: string): Promise<JobListResponse> {
  const response = await fetch(`${API_URL}/jobs/document/${documentId}`);
  return handleResponse<JobListResponse>(response);
}

// Search API
export async function search(request: SearchRequest): Promise<SearchResponse> {
  const response = await fetch(`${API_URL}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  return handleResponse<SearchResponse>(response);
}

// Chat API
export async function chat(request: ChatRequest): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  return handleResponse<ChatResponse>(response);
}

// Summary API
export async function summarizeDocument(request: SummaryRequest): Promise<SummaryResponse> {
  const response = await fetch(`${API_URL}/summarize/document`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  return handleResponse<SummaryResponse>(response);
}

export async function crossPaperSummary(
  request: CrossPaperSummaryRequest
): Promise<SummaryResponse> {
  const response = await fetch(`${API_URL}/summarize/cross`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  return handleResponse<SummaryResponse>(response);
}

export async function analyzeLastDocument(
  request: LastDocumentAnalysisRequest
): Promise<SummaryResponse> {
  const response = await fetch(`${API_URL}/summarize/analyze/last-document`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  return handleResponse<SummaryResponse>(response);
}

export async function getSummary(id: string): Promise<SummaryResponse> {
  const response = await fetch(`${API_URL}/summarize/${id}`);
  return handleResponse<SummaryResponse>(response);
}

export async function getSummaries(limit = 50): Promise<{ summaries: any[]; total: number }> {
  const response = await fetch(`${API_URL}/summarize?limit=${limit}`);
  return handleResponse<{ summaries: any[]; total: number }>(response);
}

export { ApiError };
