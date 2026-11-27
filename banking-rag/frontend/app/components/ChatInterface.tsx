
"use client";

import {
  ChatSource,
  Conversation,
  ConversationMessage,
  deleteConversation,
  getConversationMessages,
  getConversations,
  sendQuestion,
} from "@/lib/api";
import { useRouter } from "next/navigation";
import { getToken, getUserRole, removeToken } from "@/lib/auth";
import { FormEvent, useEffect, useState } from "react";
import Sidebar from "../components/Sidebar";
import Topbar from "../components/Topbar";
type Message = {
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
  retrievedSources?: ChatSource[];
  warnings?: string[];
  citationMissing?: boolean;
};

const suggestions = [
  "Combien coûte le Compte Essentiel par mois ?",
  "Quels sont les frais d'un virement SEPA ?",
  "Quelles sont les conditions du crédit immobilier ?",
];

function mapMessages(messages: ConversationMessage[]): Message[] {
  return messages.map((message) => ({
    role: message.role === "USER" ? "user" : "assistant",
    content:
      message.role === "ASSISTANT"
        ? message.content
            .replace(/\s*⚠️\s*AVERTISSEMENT\s*:[\s\S]*$/i, "")
            .trim()
        : message.content,
    sources: message.role === "ASSISTANT" ? (message.sources ?? []) : [],
    warnings: message.role === "ASSISTANT" ? (message.warnings ?? []) : [],
  }));
}

interface ChatInterfaceProps {
  initialConversationId?: string;
}

export default function ChatInterface({
  initialConversationId,
}: ChatInterfaceProps) {
    const router = useRouter()
  const [userRole, setUserRole] = useState<string>("USER");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [activeNav, setActiveNav] = useState("Assistant");
  const [loading, setLoading] = useState(false);
  const [authChecked, setAuthChecked] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");
  async function loadConversations(token: string) {
    setHistoryLoading(true);

    try {
      const data = await getConversations(token);
      setConversations(data);
    } catch (err) {
      console.error("Erreur chargement historique:", err);
    } finally {
      setHistoryLoading(false);
    }
  }

useEffect(() => {
  const token = getToken();

  if (!token) {
    router.replace("/login");
    return;
  }

  async function initialize(authToken: string) {
    setUserRole(getUserRole() ?? "USER");

    await loadConversations(authToken);

    if (initialConversationId) {
      try {
        const response = await getConversationMessages(
          initialConversationId,
          authToken
        );

        setConversationId(initialConversationId);
        setMessages(mapMessages(response.messages));
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Impossible de charger cette conversation."
        );
      }
    }

    setAuthChecked(true);
  }

  initialize(token);
}, [router, initialConversationId]);
useEffect(() => {
  if (!initialConversationId) {
    setConversationId(null);
    setMessages([]);
    setQuestion("");
    setError("");
    setActiveNav("Assistant");
  }
}, [initialConversationId]);
  async function openConversation(id: string) {
    const token = getToken();

    if (!token || loading) return;

    setError("");
    setHistoryLoading(true);

    try {
const response = await getConversationMessages(id, token);

setConversationId(id);
setMessages(mapMessages(response.messages));
setQuestion("");
setActiveNav("Assistant");

router.push(`/chat/${id}`);
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "Impossible de charger cette conversation.";

      setError(message);

      if (message.toLowerCase().includes("token")) {
        removeToken();
        router.replace("/login");
      }
    } finally {
      setHistoryLoading(false);
    }
  }

async function handleDeleteConversation(id: string) {
  const confirmed = window.confirm(
    "Voulez-vous vraiment supprimer cette conversation et tous ses messages ?"
  );

  if (!confirmed) return;

  const token = getToken();

  if (!token) {
    removeToken();
    router.replace("/login");
    return;
  }

  try {
    await deleteConversation(id, token);

    setConversations((previous) =>
      previous.filter((conversation) => conversation.id !== id)
    );

    if (conversationId === id) {
      setConversationId(null);
      setMessages([]);
      setQuestion("");
      setError("");
    }
  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Impossible de supprimer cette conversation."
    );
  }
}

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const value = question.trim();

    if (!value || loading) return;

    const token = getToken();

    if (!token) {
      removeToken();
      router.replace("/login");
      return;
    }

    setError("");
    setQuestion("");
    setMessages((previous) => [
      ...previous,
      { role: "user", content: value },
    ]);
    setLoading(true);

    try {
      const response = await sendQuestion(
        value,
        token,
        "all",
        conversationId ?? undefined,
      );

      setConversationId(response.conversation_id);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: response.answer
            .replace(/\s*⚠️\s*AVERTISSEMENT\s*:[\s\S]*$/i, "")
            .trim(),
          sources: response.sources ?? [],
          retrievedSources: response.retrieved_sources ?? [],
          warnings: response.warnings ?? [],
          citationMissing: response.citation_missing,
        },
      ]);

      await loadConversations(token);
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "Une erreur est survenue pendant la requête.";

      if (message.toLowerCase().includes("token")) {
        removeToken();
        router.replace("/login");
        return;
      }

      setError(message);
    } finally {
      setLoading(false);
    }
  }

function startNewChat() {
  setConversationId(null);
  setMessages([]);
  setQuestion("");
  setError("");
  setActiveNav("Assistant");

  router.push("/");
}

  function logout() {
    removeToken();
    router.replace("/login");
  }

  if (!authChecked) {
    return (
      <main className="app-shell">
        <div className="welcome">
          <p>Vérification de votre session...</p>
        </div>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <Sidebar
        activePage="assistant"
        onNewChat={startNewChat}
        onLogout={logout}
        conversations={conversations.map((conversation) => ({
          id: conversation.id,
          title: conversation.title,
        }))}
        activeConversationId={conversationId}
        onSelectConversation={openConversation}
        userEmail="Utilisateur"
        onDeleteConversation={handleDeleteConversation}
        userRole={userRole}
        
      />

      <section className="main-area">
        <Topbar
          title={activeNav}
          description="Votre espace de recherche documentaire bancaire"
          badge="Session connectée"
          userEmail="Utilisateur"
        />

        <div className="chat-area">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon">✳</div>
              <p className="eyebrow">VOTRE ASSISTANT BANCAIRE IA</p>

              <h2>
                Bonjour, comment
                <br />
                puis-je vous aider ?
              </h2>

              <p className="welcome-description">
                Posez vos questions sur les produits, les tarifs et les
                services bancaires. L'assistant s'appuie sur les documents
                disponibles pour vous répondre.
              </p>

              <div className="suggestion-heading">
                <span>POUR COMMENCER</span>
                <span className="suggestion-line" />
              </div>

              <div className="suggestions">
                {suggestions.map((item, index) => (
                  <button
                    key={item}
                    className="suggestion-card"
                    onClick={() => setQuestion(item)}
                  >
                    <span className="suggestion-number">0{index + 1}</span>
                    <span>{item}</span>
                    <span className="suggestion-arrow">↗</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="messages">
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`message-row ${
                    message.role === "user" ? "user-row" : ""
                  }`}
                >
                  {message.role === "assistant" && (
                    <div className="message-avatar">✳</div>
                  )}

                  <div
                    className={`message-bubble ${
                      message.role === "user"
                        ? "user-bubble"
                        : "assistant-bubble"
                    }`}
                  >
                    <p className="message-role">
                      {message.role === "user" ? "Vous" : "Aurore AI"}
                    </p>

                    <p className="message-content">{message.content}</p>

                    {message.warnings && message.warnings.length > 0 && (
                      <div className="source-preview">
                        <div>
                          <strong>Attention</strong>
                          {message.warnings.map((warning, i) => (
                            <p key={i}>{warning}</p>
                          ))}
                        </div>
                      </div>
                    )}

                    {message.sources && message.sources.length > 0 && (
                      <div className="source-preview">
                        <div>
                          <strong>Sources citées</strong>
                          {message.sources.map((source, i) => (
                            <p key={i}>
                              {source.source}
                              {source.page != null
                                ? ` — page ${source.page}`
                                : ""}
                              {source.document_version
                                ? ` — version ${source.document_version}`
                                : ""}
                            </p>
                          ))}
                        </div>
                      </div>
                    )}

                    {message.retrievedSources &&
                      message.retrievedSources.length > 0 &&
                      (!message.sources || message.sources.length === 0) && (
                        <div className="source-preview">
                          <div>
                            <strong>Documents récupérés</strong>
                            {message.retrievedSources.map((source, i) => (
                              <p key={i}>
                                {source.source}
                                {source.page != null
                                  ? ` — page ${source.page}`
                                  : ""}
                              </p>
                            ))}
                          </div>
                        </div>
                      )}

                    {message.citationMissing && (
                      <p className="login-error">
                        Aucune citation documentaire valide n'a été fournie
                        pour cette réponse.
                      </p>
                    )}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="message-row">
                  <div className="message-avatar">✳</div>
                  <div className="message-bubble assistant-bubble">
                    <p className="message-role">Aurore AI</p>
                    <p>Analyse des documents et génération de la réponse...</p>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="composer-wrapper">
          {error && <p className="login-error">{error}</p>}

          <form className="composer" onSubmit={handleSubmit}>
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Posez votre question sur les services bancaires..."
              rows={2}
              disabled={loading}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
            />

            <div className="composer-footer">
              <span className="input-hint">
                Entrée pour envoyer · Maj + Entrée pour une nouvelle ligne
              </span>

              <button
                type="submit"
                className="send-button"
                disabled={!question.trim() || loading}
              >
                {loading ? "Envoi..." : "Envoyer"} <span>↑</span>
              </button>
            </div>
          </form>

          <p className="disclaimer">
            L'assistant peut commettre des erreurs. Vérifiez les informations
            importantes dans les documents officiels.
          </p>
        </div>
      </section>
    </main>
  );
}
