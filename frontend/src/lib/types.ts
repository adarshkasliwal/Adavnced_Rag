export interface Project {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  project_id: string;
  filename: string;
  file_hash: string;
  page_count: number | null;
  status: 'pending' | 'processing' | 'done' | 'failed';
  batch_id: string | null;
  created_at: string;
}

export interface BatchStatus {
  batch_id: string;
  total: number;
  completed: number;
  failed: number;
  in_progress: number;
  errors: string[];
}

export interface Source {
  filename: string;
  page_number: number;
  excerpt: string;
  document_id: string;
  chunk_id: string;
}

export interface RetrievalTiming {
  query_expansion_ms: number;
  vector_search_ms: number;
  fulltext_search_ms: number;
  reranking_ms: number;
  llm_generation_ms: number;
  total_ms: number;
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
  timing: RetrievalTiming;
  cache_status: 'HIT' | 'SEMANTIC-HIT' | 'MISS';
  session_id: string;
}

export interface ChatHistoryEntry {
  id: string;
  project_id: string;
  session_id: string;
  role: 'user' | 'assistant';
  content: string;
  sources: Source[];
  retrieval_ms: number | null;
  created_at: string;
}
