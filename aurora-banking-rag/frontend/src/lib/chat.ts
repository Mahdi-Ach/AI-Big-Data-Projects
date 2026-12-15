import { apiRequest } from "./api";

export interface ChatSource {
  bank_name: string;
  document_title: string;
  document_category: string;
  version_number: number;
  page_number: number;
  content_type: string;
}

export interface ChatResponse {
  answer: string;
  model: string;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  sources: ChatSource[];
}

export async function sendChatMessage(
  question: string,
  bankId: string,
): Promise<ChatResponse> {
  return apiRequest<ChatResponse>(
    "/api/v1/chat",
    {
      method: "POST",
      body: JSON.stringify({
        question,
        bank_id: bankId,
      }),
    },
  );
}
