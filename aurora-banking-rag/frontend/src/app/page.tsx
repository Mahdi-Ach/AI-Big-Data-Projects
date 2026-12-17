"use client";

import { useEffect, useState, type FormEvent } from "react";
import { login, getCurrentUser, logout } from "@/lib/auth";
import {
  deleteDocument,
  getAdminStats,
  getDocuments,
  uploadDocument,
} from "@/lib/documents";
import type {
  AdminStats,
  BankDocument,
  CurrentUser,
  DocumentIngestionResponse,
} from "@/lib/types";
import { ApiError } from "@/lib/api";
import { sendChatMessage, type ChatSource } from "@/lib/chat";
type Section = "Dashboard" | "Documents" | "Ajouter un PDF" | "Assistant IA";

const navigation: { label: Section; icon: string }[] = [
  { label: "Dashboard", icon: "▦" },
  { label: "Documents", icon: "▤" },
  { label: "Ajouter un PDF", icon: "↑" },
  { label: "Assistant IA", icon: "✦" },
];

const emptyStats: AdminStats = {
  documents_count: 0,
  versions_count: 0,
  chunks_count: 0,
  embeddings_count: 0,
};
type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
  model?: string;
};
export default function Home() {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [stats, setStats] = useState<AdminStats>(emptyStats);
  const [documents, setDocuments] = useState<BankDocument[]>([]);
  const [active, setActive] = useState<Section>("Dashboard");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginLoading, setLoginLoading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("tarifs");
  const [effectiveFrom, setEffectiveFrom] = useState("");
  const [effectiveUntil, setEffectiveUntil] = useState("");
  const [language, setLanguage] = useState("fr");
  const [description, setDescription] = useState("");
  const [uploadResult, setUploadResult] =
    useState<DocumentIngestionResponse | null>(null);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");
  const [deletingDocumentId, setDeletingDocumentId] = useState<string | null>(
    null,
  );

  async function refreshDashboard() {
    const [newStats, newDocuments] = await Promise.all([
      getAdminStats(),
      getDocuments(),
    ]);

    setStats(newStats);
    setDocuments(newDocuments);
  }
  useEffect(() => {
    async function restoreSession() {
      try {
        const currentUser = await getCurrentUser();

        if (currentUser.role !== "admin") {
          await logout();
          return;
        }

        setUser(currentUser);

        try {
          await refreshDashboard();
        } catch {
          setError(
            "Session restaurée, mais impossible de charger les données.",
          );
        }
      } catch {
        setUser(null);
      } finally {
        setAuthLoading(false);
      }
    }

    void restoreSession();
  }, []);
  async function handleSendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const question = chatInput.trim();

    if (!question || !user || chatLoading) return;

    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: question,
    };

    setChatMessages((previous) => [...previous, userMessage]);
    setChatInput("");
    setChatError("");
    setChatLoading(true);

    try {
      const response = await sendChatMessage(question, user.bank_id);

      const assistantMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response.answer,
        sources: response.sources,
        model: response.model,
      };

      setChatMessages((previous) => [...previous, assistantMessage]);
    } catch (err) {
      setChatError(
        err instanceof Error
          ? err.message
          : "Impossible d'obtenir une réponse de l'assistant.",
      );
    } finally {
      setChatLoading(false);
    }
  }
  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    console.log("HANDLE LOGIN déclenché");
    setError("");
    setLoginLoading(true);

    try {
      console.log("1. Envoi de la requête LOGIN");

      await login(email, password);

      console.log("2. LOGIN réussi, récupération du profil");

      const currentUser = await getCurrentUser();

      console.log("3. Profil récupéré :", currentUser);

      if (currentUser.role !== "admin") {
        await logout();
        throw new Error("Accès réservé aux administrateurs.");
      }

      setUser(currentUser);
      setPassword("");

      try {
        await refreshDashboard();
      } catch {
        setError(
          "Connexion réussie, mais impossible de charger les données. Réessayez.",
        );
      }
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : "Une erreur est survenue pendant la connexion.",
      );
    } finally {
      setLoginLoading(false);
    }
  }

  async function handleRefresh() {
    setError("");
    setLoading(true);

    try {
      await refreshDashboard();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Impossible de charger les données.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleDeleteDocument(document: BankDocument) {
    if (deletingDocumentId) return;

    const confirmed = window.confirm(
      `Voulez-vous vraiment supprimer le document "${document.title}" ?\n\nToutes ses versions, ses chunks, ses embeddings et son fichier PDF seront supprimés définitivement.`,
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");
    setDeletingDocumentId(document.id);

    try {
      await deleteDocument(document.id);
      await refreshDashboard();

      setSuccess(`Le document "${document.title}" a été supprimé.`);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Impossible de supprimer le document.",
      );
    } finally {
      setDeletingDocumentId(null);
    }
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!file) {
      setError("Veuillez sélectionner un fichier PDF.");
      return;
    }

    setError("");
    setSuccess("");
    setUploadResult(null);
    setLoading(true);

    try {
      const result = await uploadDocument(file, {
        title,
        category,
        effective_from: effectiveFrom,
        effective_until: effectiveUntil || undefined,
        language,
        description: description || undefined,
      });

      setUploadResult(result);
      setSuccess("Document importé et indexé avec succès.");

      await refreshDashboard();

      setFile(null);
      setTitle("");
      setCategory("tarifs");
      setEffectiveFrom("");
      setEffectiveUntil("");
      setLanguage("fr");
      setDescription("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Échec de l'importation du document.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleLogout() {
    try {
      await logout();
    } catch {
      setError("Impossible de contacter le serveur pour fermer la session.");
    } finally {
      setUser(null);
      setStats(emptyStats);
      setDocuments([]);
      setActive("Dashboard");
      setError("");
      setSuccess("");
      setPassword("");
      setChatMessages([]);
    }
  }

  function formatDate(value: string) {
    return new Intl.DateTimeFormat("fr-FR").format(new Date(value));
  }

  function getLatestVersion(document: BankDocument) {
    return [...document.versions].sort(
      (a, b) => b.version_number - a.version_number,
    )[0];
  }

  function getStatusStyle(status?: string) {
    switch (status) {
      case "ready":
        return "bg-emerald-50 text-emerald-700";
      case "processing":
        return "bg-amber-50 text-amber-700";
      case "failed":
        return "bg-red-50 text-red-700";
      default:
        return "bg-slate-100 text-slate-600";
    }
  }

  const statCards = [
    {
      label: "Documents",
      value: stats.documents_count,
      detail: "Documents enregistrés",
      icon: "▤",
    },
    {
      label: "Versions",
      value: stats.versions_count,
      detail: "Versions archivées",
      icon: "◷",
    },
    {
      label: "Chunks indexés",
      value: stats.chunks_count,
      detail: "Contenus exploitables",
      icon: "▦",
    },
    {
      label: "Embeddings",
      value: stats.embeddings_count,
      detail: "Vecteurs générés",
      icon: "✧",
    },
  ];
  if (authLoading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#f5f7fb]">
        <div className="text-center">
          <div className="mb-3 text-lg font-semibold text-[#102b46]">
            Aurora Banking
          </div>
          <p className="text-sm text-slate-500">
            Vérification de votre session...
          </p>
        </div>
      </main>
    );
  }
  if (!user) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#f5f7fb] px-5 py-10">
        <div className="w-full max-w-md">
          <div className="mb-8 text-center">
            <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-[#102b46] text-3xl font-bold text-white">
              A
            </div>
            <h1 className="text-2xl font-bold tracking-wide text-[#102b46]">
              AURORA
            </h1>
            <p className="mt-1 text-xs tracking-[0.2em] text-slate-400">
              BANKING INTELLIGENCE
            </p>
          </div>

          <form
            onSubmit={handleLogin}
            className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm"
          >
            <h2 className="text-xl font-bold text-[#102b46]">
              Connexion administrateur
            </h2>
            <p className="mt-2 text-sm text-slate-500">
              Connectez-vous pour gérer votre base documentaire bancaire.
            </p>

            {error && (
              <div className="mt-5 rounded-xl bg-red-50 p-3 text-sm text-red-700">
                {error}
              </div>
            )}

            <label className="mt-6 block text-sm font-medium text-slate-700">
              Adresse email
            </label>
            <input
              type="email"
              required
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="admin@banque.fr"
              className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none transition focus:border-[#168b91] focus:ring-2 focus:ring-[#168b91]/10"
            />

            <label className="mt-5 block text-sm font-medium text-slate-700">
              Mot de passe
            </label>
            <input
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Votre mot de passe"
              className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none transition focus:border-[#168b91] focus:ring-2 focus:ring-[#168b91]/10"
            />

            <button
              type="submit"
              disabled={loginLoading}
              className="mt-7 w-full rounded-xl bg-[#102b46] px-5 py-3 font-medium text-white transition hover:bg-[#19466b] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loginLoading ? "Connexion..." : "Se connecter"}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-400">
            Aurora Banking RAG · Espace sécurisé
          </p>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#f5f7fb] text-slate-800">
      <aside className="fixed inset-y-0 left-0 hidden w-64 flex-col border-r border-slate-200 bg-white px-5 py-7 md:flex">
        <div className="mb-12 flex items-center gap-3 px-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#102b46] text-xl font-bold text-white">
            A
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-wide">AURORA</h1>
            <p className="text-xs text-slate-400">BANKING INTELLIGENCE</p>
          </div>
        </div>

        <p className="mb-4 px-3 text-xs font-semibold uppercase tracking-widest text-slate-400">
          Administration
        </p>

        <nav className="space-y-2">
          {navigation.map((item) => (
            <button
              key={item.label}
              onClick={() => {
                setActive(item.label);
                setError("");
                setSuccess("");
              }}
              className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-sm font-medium transition ${
                active === item.label
                  ? "bg-[#102b46] text-white shadow-lg shadow-blue-950/10"
                  : "text-slate-500 hover:bg-slate-100"
              }`}
            >
              <span className="text-lg">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>

        <div className="mt-auto rounded-2xl bg-[#f1f5f9] p-4">
          <p className="text-sm font-semibold">Aurora RAG</p>
          <p className="mt-1 text-xs text-slate-500">
            Assistant bancaire intelligent
          </p>
          <div className="mt-4 flex items-center gap-2 text-xs text-emerald-600">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            Interface administrateur
          </div>
        </div>
      </aside>

      <section className="md:ml-64">
        <header className="flex min-h-20 items-center justify-between border-b border-slate-200 bg-white px-6 py-4 md:px-10">
          <div>
            <p className="text-sm text-slate-400">Aurora / Administration</p>
            <h2 className="text-lg font-semibold">{active}</h2>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-semibold">{user.full_name}</p>
              <p className="text-xs text-slate-400">{user.email}</p>
            </div>
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[#dce9f3] font-semibold text-[#102b46]">
              {user.full_name.charAt(0).toUpperCase()}
            </div>
            <button
              onClick={handleLogout}
              className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 transition hover:bg-slate-50"
            >
              Déconnexion
            </button>
          </div>
        </header>

        <div className="p-6 md:p-10">
          {error && (
            <div className="mb-6 rounded-xl border border-red-100 bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>
          )}

          {success && (
            <div className="mb-6 rounded-xl border border-emerald-100 bg-emerald-50 p-4 text-sm text-emerald-700">
              {success}
            </div>
          )}

          {active === "Dashboard" && (
            <>
              <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
                <div>
                  <p className="mb-2 text-sm font-medium text-[#168b91]">
                    VUE D&apos;ENSEMBLE
                  </p>
                  <h1 className="text-3xl font-bold tracking-tight text-[#102b46]">
                    Bonjour, {user.full_name}
                  </h1>
                  <p className="mt-2 text-slate-500">
                    Gérez vos documents bancaires et votre base de connaissances
                    RAG.
                  </p>
                </div>

                <button
                  onClick={handleRefresh}
                  disabled={loading}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
                >
                  {loading ? "Actualisation..." : "Actualiser"}
                </button>
              </div>

              <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
                {statCards.map((stat) => (
                  <div
                    key={stat.label}
                    className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
                  >
                    <div className="mb-5 flex items-center justify-between">
                      <p className="text-sm text-slate-500">{stat.label}</p>
                      <span className="text-xl text-[#168b91]">
                        {stat.icon}
                      </span>
                    </div>
                    <p className="text-3xl font-bold text-[#102b46]">
                      {stat.value}
                    </p>
                    <p className="mt-2 text-xs text-slate-400">{stat.detail}</p>
                  </div>
                ))}
              </div>

              <div className="mt-8 grid gap-6 xl:grid-cols-3">
                <div className="rounded-2xl border border-slate-200 bg-white p-7 xl:col-span-2">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="font-semibold text-[#102b46]">
                        Gestion documentaire
                      </h3>
                      <p className="mt-1 text-sm text-slate-500">
                        Gérez les sources de connaissances de votre assistant.
                      </p>
                    </div>
                    <span className="rounded-lg bg-[#e7f4f4] px-3 py-1 text-xs font-medium text-[#168b91]">
                      PDF
                    </span>
                  </div>

                  <div className="mt-8 rounded-xl border-2 border-dashed border-slate-200 px-5 py-10 text-center">
                    <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#e7f4f4] text-2xl text-[#168b91]">
                      ↑
                    </div>
                    <h4 className="mt-4 font-semibold text-[#102b46]">
                      Ajouter un document bancaire
                    </h4>
                    <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
                      Importez vos PDF pour les intégrer à la base de
                      connaissances de l&apos;assistant Aurora.
                    </p>
                    <button
                      onClick={() => setActive("Ajouter un PDF")}
                      className="mt-5 rounded-xl bg-[#102b46] px-5 py-3 text-sm font-medium text-white transition hover:bg-[#19466b]"
                    >
                      Préparer un import
                    </button>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-7">
                  <h3 className="font-semibold text-[#102b46]">Pipeline RAG</h3>
                  <p className="mt-1 text-sm text-slate-500">
                    Étapes du traitement documentaire
                  </p>

                  <div className="mt-7 space-y-6">
                    {[
                      ["01", "Extraction PDF"],
                      ["02", "Détection des structures"],
                      ["03", "Découpage en chunks"],
                      ["04", "Génération des embeddings"],
                      ["05", "Indexation PostgreSQL"],
                    ].map(([number, label]) => (
                      <div key={number} className="flex items-center gap-4">
                        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#e7f4f4] text-xs font-bold text-[#168b91]">
                          {number}
                        </div>
                        <p className="text-sm font-medium text-slate-700">
                          {label}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-7">
                <div className="mb-5 flex items-center justify-between">
                  <div>
                    <h3 className="font-semibold text-[#102b46]">
                      Documents récents
                    </h3>
                    <p className="mt-1 text-sm text-slate-500">
                      Derniers documents enregistrés.
                    </p>
                  </div>
                  <button
                    onClick={() => setActive("Documents")}
                    className="text-sm font-medium text-[#168b91] hover:underline"
                  >
                    Tout afficher
                  </button>
                </div>

                {documents.length === 0 ? (
                  <p className="py-6 text-center text-sm text-slate-400">
                    Aucun document enregistré.
                  </p>
                ) : (
                  <div className="divide-y divide-slate-100">
                    {documents.slice(0, 5).map((document) => {
                      const version = getLatestVersion(document);
                      return (
                        <div
                          key={document.id}
                          className="flex flex-wrap items-center justify-between gap-3 py-4"
                        >
                          <div>
                            <p className="text-sm font-semibold text-[#102b46]">
                              {document.title}
                            </p>
                            <p className="mt-1 text-xs text-slate-400">
                              {document.category}
                              {version
                                ? ` · Version ${version.version_number}`
                                : ""}
                            </p>
                          </div>
                          <span
                            className={`rounded-full px-3 py-1 text-xs font-medium ${getStatusStyle(version?.status)}`}
                          >
                            {version?.status ?? "Inconnu"}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </>
          )}

          {active === "Documents" && (
            <>
              <div className="mb-8">
                <h1 className="text-3xl font-bold text-[#102b46]">
                  Documents bancaires
                </h1>
                <p className="mt-2 text-slate-500">
                  Consultez les documents et leurs versions indexées.
                </p>
              </div>

              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                {documents.length === 0 ? (
                  <p className="p-10 text-center text-sm text-slate-400">
                    Aucun document disponible.
                  </p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                        <tr>
                          <th className="px-6 py-4">Document</th>
                          <th className="px-6 py-4">Catégorie</th>
                          <th className="px-6 py-4">Version</th>
                          <th className="px-6 py-4">Date d&apos;effet</th>
                          <th className="px-6 py-4">Statut</th>
                          <th className="px-6 py-4 text-right">Actions</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {documents.map((document) => {
                          const version = getLatestVersion(document);

                          return (
                            <tr key={document.id} className="hover:bg-slate-50">
                              <td className="px-6 py-4 font-medium text-[#102b46]">
                                {document.title}
                              </td>

                              <td className="px-6 py-4 text-slate-500">
                                {document.category}
                              </td>

                              <td className="px-6 py-4 text-slate-500">
                                {version ? `V${version.version_number}` : "—"}
                              </td>

                              <td className="px-6 py-4 text-slate-500">
                                {version
                                  ? formatDate(version.effective_from)
                                  : "—"}
                              </td>

                              <td className="px-6 py-4">
                                <span
                                  className={`rounded-full px-3 py-1 text-xs font-medium ${getStatusStyle(version?.status)}`}
                                >
                                  {version?.status ?? "Inconnu"}
                                </span>
                              </td>

                              <td className="px-6 py-4 text-right">
                                <button
                                  type="button"
                                  onClick={() => handleDeleteDocument(document)}
                                  disabled={deletingDocumentId !== null}
                                  className="rounded-lg border border-red-200 px-3 py-2 text-xs font-medium text-red-600 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                  {deletingDocumentId === document.id
                                    ? "Suppression..."
                                    : "Supprimer"}
                                </button>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </>
          )}

          {active === "Ajouter un PDF" && (
            <>
              <div className="mb-8">
                <h1 className="text-3xl font-bold text-[#102b46]">
                  Ajouter un document
                </h1>
                <p className="mt-2 text-slate-500">
                  Importez un PDF et lancez son traitement RAG.
                </p>
              </div>

              <form
                onSubmit={handleUpload}
                className="max-w-3xl rounded-2xl border border-slate-200 bg-white p-7 shadow-sm"
              >
                <label className="block text-sm font-medium text-slate-700">
                  Fichier PDF
                </label>
                <input
                  type="file"
                  accept=".pdf,application/pdf"
                  required
                  onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                  className="mt-2 block w-full rounded-xl border border-slate-200 p-3 text-sm file:mr-4 file:rounded-lg file:border-0 file:bg-[#e7f4f4] file:px-4 file:py-2 file:text-sm file:font-medium file:text-[#168b91]"
                />
                <p className="mt-2 text-xs text-slate-400">
                  Format PDF uniquement · Taille maximale : 20 Mo.
                </p>

                <div className="mt-6 grid gap-5 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Titre du document
                    </label>
                    <input
                      required
                      maxLength={255}
                      value={title}
                      onChange={(event) => setTitle(event.target.value)}
                      placeholder="Ex. Tarifs particuliers 2026"
                      className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#168b91]"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Catégorie
                    </label>
                    <input
                      required
                      maxLength={100}
                      value={category}
                      onChange={(event) => setCategory(event.target.value)}
                      placeholder="Ex. tarifs"
                      className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#168b91]"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Date de début d&apos;effet
                    </label>
                    <input
                      type="date"
                      required
                      value={effectiveFrom}
                      onChange={(event) => setEffectiveFrom(event.target.value)}
                      className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#168b91]"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Date de fin d&apos;effet (facultative)
                    </label>
                    <input
                      type="date"
                      min={effectiveFrom || undefined}
                      value={effectiveUntil}
                      onChange={(event) => setEffectiveUntil(event.target.value)}
                      className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#168b91]"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Langue
                    </label>
                    <select
                      value={language}
                      onChange={(event) => setLanguage(event.target.value)}
                      className="mt-2 w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-[#168b91]"
                    >
                      <option value="fr">Français</option>
                      <option value="en">Anglais</option>
                      <option value="ar">Arabe</option>
                    </select>
                  </div>
                </div>

                <div className="mt-6">
                  <label className="block text-sm font-medium text-slate-700">
                    Description (facultative)
                  </label>
                  <textarea
                    maxLength={1000}
                    rows={3}
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    placeholder="Description du document..."
                    className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#168b91]"
                  />
                </div>

                <button
                  type="submit"
                  disabled={loading || !file}
                  className="mt-7 rounded-xl bg-[#102b46] px-6 py-3 text-sm font-medium text-white transition hover:bg-[#19466b] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {loading
                    ? "Importation et indexation..."
                    : "Importer et indexer"}
                </button>
              </form>

              {uploadResult && (
                <div className="mt-6 max-w-3xl rounded-2xl border border-emerald-100 bg-white p-6">
                  <h3 className="font-semibold text-emerald-700">
                    Résultat de l&apos;indexation
                  </h3>
                  <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
                    {[
                      ["Pages", uploadResult.pages_count],
                      ["Chunks", uploadResult.chunks_count],
                      ["Embeddings", uploadResult.embeddings_count],
                      ["Version", uploadResult.version_number],
                    ].map(([label, value]) => (
                      <div key={label} className="rounded-xl bg-slate-50 p-4">
                        <p className="text-xs text-slate-500">{label}</p>
                        <p className="mt-1 text-2xl font-bold text-[#102b46]">
                          {value}
                        </p>
                      </div>
                    ))}
                  </div>
                  <p className="mt-4 text-xs text-slate-400">
                    Statut : {uploadResult.status}
                  </p>
                </div>
              )}
            </>
          )}

          {active === "Assistant IA" && (
            <section className="flex h-[calc(100vh-180px)] min-h-[550px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-100 bg-white px-6 py-5">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#102b46] text-xl text-white">
                    ✦
                  </div>
                  <div>
                    <h1 className="font-semibold text-[#102b46]">
                      Aurora Assistant
                    </h1>
                    <p className="text-xs text-slate-500">
                      Assistant bancaire intelligent · Banque Aurore
                    </p>
                  </div>
                  <span className="ml-auto rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
                    Connecté
                  </span>
                </div>
              </div>

              <div className="flex-1 space-y-6 overflow-y-auto bg-[#f8fafc] p-6">
                {chatMessages.length === 0 && (
                  <div className="flex min-h-full flex-col items-center justify-center text-center">
                    <div className="mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-[#102b46] text-3xl text-white">
                      ✦
                    </div>
                    <h2 className="text-xl font-semibold text-[#102b46]">
                      Bonjour, comment puis-je vous aider ?
                    </h2>
                    <p className="mt-2 max-w-md text-sm text-slate-500">
                      Posez vos questions sur les tarifs, les comptes et les
                      services bancaires de la Banque Aurore.
                    </p>
                    <div className="mt-7 grid w-full max-w-xl gap-3 sm:grid-cols-2">
                      {[
                        "Quels sont les frais de tenue de compte ?",
                        "Quel est le tarif de la carte Visa Classic ?",
                        "Quels sont les services de l'offre Essentiel ?",
                        "Quelles sont les conditions de l'offre Premium ?",
                      ].map((suggestion) => (
                        <button
                          key={suggestion}
                          type="button"
                          onClick={() => setChatInput(suggestion)}
                          className="rounded-xl border border-slate-200 bg-white p-4 text-left text-sm text-slate-600 transition hover:border-[#168b91] hover:bg-[#f0fafa]"
                        >
                          {suggestion}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {chatMessages.map((message) => (
                  <div
                    key={message.id}
                    className={`flex ${
                      message.role === "user" ? "justify-end" : "justify-start"
                    }`}
                  >
                    <div
                      className={`max-w-[85%] rounded-2xl p-5 ${
                        message.role === "user"
                          ? "rounded-br-sm bg-[#102b46] text-white"
                          : "rounded-bl-sm border border-slate-100 bg-white text-slate-700 shadow-sm"
                      }`}
                    >
                      {message.role === "assistant" && (
                        <p className="mb-3 text-xs font-semibold text-[#168b91]">
                          ✦ Aurora Assistant
                        </p>
                      )}

                      <p className="whitespace-pre-wrap text-sm leading-7">
                        {message.content}
                      </p>

                      {message.sources && message.sources.length > 0 && (
                        <div className="mt-5 border-t border-slate-100 pt-4">
                          <p className="mb-3 text-xs font-semibold text-[#102b46]">
                            Sources documentaires
                          </p>
                          <div className="space-y-2">
                            {message.sources.map((source, index) => (
                              <div
                                key={`${message.id}-${index}`}
                                className="rounded-xl bg-slate-50 p-3"
                              >
                                <p className="text-xs font-medium text-slate-700">
                                  {source.document_title}
                                </p>
                                <p className="mt-1 text-xs text-slate-500">
                                  {source.bank_name} · Page {source.page_number}
                                  {" · "}Version {source.version_number}
                                </p>
                                <p className="mt-1 text-[11px] text-slate-400">
                                  Catégorie : {source.document_category} · Type
                                  : {source.content_type}
                                </p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {message.model && (
                        <p className="mt-3 text-[11px] text-slate-400">
                          Modèle : {message.model}
                        </p>
                      )}
                    </div>
                  </div>
                ))}

                {chatLoading && (
                  <div className="flex justify-start">
                    <div className="rounded-2xl rounded-bl-sm border border-slate-100 bg-white px-5 py-4 shadow-sm">
                      <p className="text-sm text-slate-500">
                        Aurora prépare votre réponse...
                      </p>
                      <div className="mt-3 flex gap-1">
                        <span className="h-2 w-2 animate-bounce rounded-full bg-[#168b91]" />
                        <span className="h-2 w-2 animate-bounce rounded-full bg-[#168b91] [animation-delay:150ms]" />
                        <span className="h-2 w-2 animate-bounce rounded-full bg-[#168b91] [animation-delay:300ms]" />
                      </div>
                    </div>
                  </div>
                )}

                {chatError && (
                  <div className="rounded-xl border border-red-100 bg-red-50 p-4 text-sm text-red-700">
                    {chatError}
                  </div>
                )}
              </div>

              <form
                onSubmit={handleSendMessage}
                className="border-t border-slate-100 bg-white p-4 sm:p-5"
              >
                <div className="mx-auto flex max-w-4xl items-end gap-3 rounded-2xl border border-slate-200 bg-white p-2 focus-within:border-[#168b91]">
                  <textarea
                    value={chatInput}
                    onChange={(event) => setChatInput(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" && !event.shiftKey) {
                        event.preventDefault();
                        event.currentTarget.form?.requestSubmit();
                      }
                    }}
                    placeholder="Posez votre question à Aurora..."
                    rows={1}
                    maxLength={2000}
                    disabled={chatLoading}
                    className="max-h-32 min-h-11 flex-1 resize-y bg-transparent px-3 py-3 text-sm text-slate-700 outline-none placeholder:text-slate-400"
                  />
                  <button
                    type="submit"
                    disabled={!chatInput.trim() || chatLoading}
                    className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#102b46] text-lg text-white transition hover:bg-[#19466b] disabled:cursor-not-allowed disabled:opacity-40"
                    aria-label="Envoyer le message"
                  >
                    ↑
                  </button>
                </div>
                <p className="mt-2 text-center text-[11px] text-slate-400">
                  Les réponses sont générées à partir des documents bancaires
                  indexés.
                </p>
              </form>
            </section>
          )}

          <p className="mt-10 text-center text-xs text-slate-400">
            Aurora Banking RAG · Administration · 2026
          </p>
        </div>
      </section>
    </main>
  );
}
