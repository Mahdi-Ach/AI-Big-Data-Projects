"use client";

import Link from "next/link";
import Brand from "./Brand";
import { useRouter } from "next/navigation";

interface SidebarProps {
  activePage?: "assistant" | "documents";
  onNewChat?: () => void;
  onLogout?: () => void;
  conversations?: {
    id: string;
    title: string;
  }[];
  activeConversationId?: string | null;
  onSelectConversation?: (id: string) => void;
  userEmail?: string;
  onDeleteConversation?: (id: string) => void;
  userRole?: string;
}

export default function Sidebar({
  activePage = "assistant",
  onNewChat,
  onLogout,
  conversations = [],
  activeConversationId,
  onSelectConversation,
  userEmail = "Utilisateur",
  onDeleteConversation,
  userRole = "USER",
}: SidebarProps) {
  const router = useRouter();
  return (
    <aside className="sidebar">
      <Brand />

      <button type="button" className="new-chat" onClick={onNewChat}>
        <span>+</span>
        Nouvelle conversation
      </button>

      <nav className="sidebar-nav">
<Link
  href="/"
  className={`nav-item ${activePage === "assistant" ? "active" : ""}`}
  onClick={onNewChat}
>
  <span>◈</span> Assistant
</Link>

        {userRole === "ADMIN" && (
          <Link
            href="/admin/documents"
            className={`nav-item ${activePage === "documents" ? "active" : ""}`}
          >
            <span>▤</span>
            Documents
          </Link>
        )}
      </nav>

      <div className="sidebar-history">
        <p className="sidebar-section-title">HISTORIQUE</p>

        {conversations.length === 0 ? (
          <p className="sidebar-empty">Aucune conversation</p>
        ) : (
          conversations.map((conversation) => (
            <div
              key={conversation.id}
              className={`history-item ${
                activeConversationId === conversation.id ? "active" : ""
              }`}
            >
              <button
                type="button"
                className="history-select"
                onClick={() => {
  onSelectConversation?.(conversation.id);
  router.push(`/chat/${conversation.id}`);
}}
                title={conversation.title}
              >
                <span>◷</span>
                <span className="history-title">{conversation.title}</span>
              </button>

              <button
                type="button"
                className="history-delete"
                onClick={() => onDeleteConversation?.(conversation.id)}
                title="Supprimer la conversation"
                aria-label="Supprimer la conversation"
              >
                🗑
              </button>
            </div>
          ))
        )}
      </div>

      <div className="sidebar-bottom">
        <div className="sidebar-user">
          <div className="user-avatar">{userEmail.charAt(0).toUpperCase()}</div>

          <div className="user-info">
            <span className="user-name">{userEmail}</span>
            <span className="user-role">Compte connecté</span>
          </div>
        </div>

        <button type="button" className="logout-button" onClick={onLogout}>
          Déconnexion
        </button>
      </div>
    </aside>
  );
}
