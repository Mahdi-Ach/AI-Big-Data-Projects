const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export interface AuthResponse {
  access_token: string;
  token_type: string;
}

export interface UserResponse {
  user_id: string;
  email: string;
  role: string;
  is_active: boolean;
}

export interface ChatSource {
  source_id?: string;
  source: string;
  page?: number | string | null;
  section?: string;
  document_status?: string;
  document_version?: string;
  valid_from?: string | null;
  valid_until?: string | null;
  is_fictional?: boolean;
}

export interface ChatResponse {
  conversation_id: string;
  answer: string;
  sources: ChatSource[];
  retrieved_sources: ChatSource[];
  warnings: string[];
  citation_missing: boolean;
  invalid_citations: string[];
  context_size: number;
}

export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationMessage {
  id: string;
  role: "USER" | "ASSISTANT";
  content: string;
  sources: ChatSource[];
  warnings: string[];
  created_at: string;
}

export interface AdminDocument {
  document_id: string;
  filename: string;
  institution: string;
  document_version: string;
  document_status: string;
  is_fictional: boolean;
  source_type: string;
  valid_from: string | null;
  valid_until: string | null;
  replaced_by: string | null;
  access_level: "PUBLIC" | "ROLE" | "PRIVATE";
  allowed_roles: string[];
  allowed_users: string[];
  created_at: string;
  chunks_count: number;
}

export interface AdminDocumentsResponse {
  total: number;
  documents: AdminDocument[];
}

export interface UploadDocumentData {
  file: File;
  institution: string;
  document_type: string;
  document_version: string;
  document_status: string;
  is_fictional: boolean;
  valid_from?: string;
  valid_until?: string;
  replaced_by?: string;
  currency: string;
  access_level: "PUBLIC" | "ROLE" | "PRIVATE";
  allowed_roles?: string;
  allowed_users?: string;
}

export interface ConversationMessagesResponse {
  conversation_id: string;
  messages: ConversationMessage[];
}

async function request<T>(
  endpoint: string,
  options: RequestInit = {},
  token?: string
): Promise<T> {
  const headers = new Headers(options.headers);

  headers.set("Content-Type", "application/json");

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let message = `Erreur HTTP ${response.status}`;

    try {
      const data = await response.json();
      message = data.detail || message;
    } catch {}

    throw new Error(message);
    
  }

  return response.json() as Promise<T>;
}

export function register(
  email: string,
  password: string
): Promise<UserResponse> {
  return request("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function login(
  email: string,
  password: string
): Promise<AuthResponse> {
  return request("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function sendQuestion(
  question: string,
  token: string,
  documentMode: "all" | "current" | "historical" = "all",
  conversationId?: string
): Promise<ChatResponse> {
  return request<ChatResponse>(
    "/chat",
    {
      method: "POST",
      body: JSON.stringify({
        question,
        document_mode: documentMode,
        conversation_id: conversationId ?? null,
      }),
    },
    token
  );
}

export function getConversations(
  token: string
): Promise<Conversation[]> {
  return request("/conversations", {}, token);
}

export function getConversationMessages(
  conversationId: string,
  token: string
): Promise<ConversationMessagesResponse> {
  return request(
    `/conversations/${conversationId}/messages`,
    {},
    token
  );
}


export function deleteConversation(
  conversationId: string,
  token: string
): Promise<{ message: string }> {
  return request(
    `/conversations/${conversationId}`,
    { method: "DELETE" },
    token
  );
}


export function checkBackend(): Promise<{
  status: string;
  service: string;
}> {
  return request("/health");
}

export async function getAdminDocuments(
  token: string
): Promise<AdminDocumentsResponse> {
  return request<AdminDocumentsResponse>(
    "/admin/documents",
    {},
    token
  );
}

export async function uploadAdminDocument(
  data: UploadDocumentData,
  token: string
): Promise<Record<string, unknown>> {
  const formData = new FormData();

  Object.entries(data).forEach(([key, value]) => {
    if (value !== undefined && value !== "") {
      formData.append(key, value instanceof File ? value : String(value));
    }
  });

  const response = await fetch(`${API_URL}/admin/documents/upload`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: formData,
  });

  if (!response.ok) {
    let message = `Erreur HTTP ${response.status}`;

    try {
      const result = await response.json();
      message = result.detail || message;
    } catch {}

    throw new Error(message);
  }

  return response.json();
}

export async function deleteAdminDocument(
  documentId: string,
  token: string
): Promise<{ message: string; document_id: string; filename: string }> {
  return request(
    `/admin/documents/${documentId}`,
    { method: "DELETE" },
    token
  );
}
