export interface LoginResponse {
  message: string;
}

export interface CurrentUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  bank_id: string;
}

export type DocumentStatus =
  | "pending"
  | "processing"
  | "ready"
  | "failed";

export interface DocumentVersion {
  id: string;
  version_number: number;
  language: string;
  effective_from: string;
  effective_until: string | null;
  status: DocumentStatus;
  created_at: string;
}

export interface BankDocument {
  id: string;
  title: string;
  category: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  versions: DocumentVersion[];
}

export interface DocumentIngestionResponse {
  document_id: string;
  document_version_id: string;
  version_number: number;
  file_hash: string;
  pages_count: number;
  chunks_count: number;
  embeddings_count: number;
  status: DocumentStatus;
}

export interface AdminStats {
  documents_count: number;
  versions_count: number;
  chunks_count: number;
  embeddings_count: number;
}
