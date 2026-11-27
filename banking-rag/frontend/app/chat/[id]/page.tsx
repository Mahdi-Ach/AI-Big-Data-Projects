"use client";

import { useParams } from "next/navigation";
import { Suspense } from "react";
import ChatInterface from "../../components/ChatInterface";

function ChatContent() {
  const params = useParams<{ id: string }>();

  return <ChatInterface initialConversationId={params.id} />;
}

export default function ChatPage() {
  return (
    <Suspense fallback={<p>Chargement de la conversation...</p>}>
      <ChatContent />
    </Suspense>
  );
}