import { apiRequest } from "./api";
import type {
  AdminStats,
  BankDocument,
  DocumentIngestionResponse,
} from "./types";

export async function getDocuments(): Promise<BankDocument[]> {
  return apiRequest<BankDocument[]>("/api/v1/admin/documents");
}

export async function uploadDocument(
  file: File,
  metadata: {
    title: string;
    category: string;
    effective_from: string;
    language: string;
    effective_until?: string;
    description?: string;
  },
): Promise<DocumentIngestionResponse> {
  const formData = new FormData();

  formData.append("file", file);
  formData.append("title", metadata.title);
  formData.append("category", metadata.category);
  formData.append("effective_from", metadata.effective_from);
  formData.append("language", metadata.language);

  if (metadata.effective_until) {
    formData.append("effective_until", metadata.effective_until);
  }

  if (metadata.description) {
    formData.append("description", metadata.description);
  }

  return apiRequest<DocumentIngestionResponse>(
    "/api/v1/admin/documents/upload",
    {
      method: "POST",
      body: formData,
    },
  );
}

export async function deleteDocument(
  documentId: string,
): Promise<void> {
  await apiRequest<void>(
    `/api/v1/admin/documents/${documentId}`,
    {
      method: "DELETE",
    },
  );
}

export async function getAdminStats(): Promise<AdminStats> {
  return apiRequest<AdminStats>("/api/v1/admin/stats");
}
