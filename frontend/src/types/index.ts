export interface DocumentItem {
  document_id: string;
  file_name: string;
  paper_title: string;
  num_pages: number;
}

export interface SourceChunk {
  chunk_id?: string;
  document_id?: string;
  file_name?: string;
  page_number?: number;
  content_preview: string;
  score?: number;
}

export interface WebSource {
  title: string;
  url: string;
  snippet: string;
  score?: number;
}

export interface RetrievalMetadata {
  retrieved_chunks: number;
  selected_documents: number;
  average_similarity: number;
}

export type RoutingDecision = 'DOCUMENT_ONLY' | 'HYBRID' | 'WEB_ONLY';

export interface ChatRequest {
  question: string;
  session_id: string;
  selected_document_ids: string[];
  enable_web_search: boolean;
}

export interface ChatResponse {
  answer: string;
  session_id: string;
  routing_decision: RoutingDecision;
  document_sources: SourceChunk[];
  web_sources: WebSource[];
  retrieval_metadata?: RetrievalMetadata;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: number;
  routing_decision?: RoutingDecision;
  document_sources?: SourceChunk[];
  web_sources?: WebSource[];
  retrieval_metadata?: RetrievalMetadata;
}
