"use client";

import { useEffect, useState, FormEvent } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "../../components/Sidebar";
import Topbar from "../../components/Topbar";
import {
  AdminDocument,
  getAdminDocuments,
  uploadAdminDocument,
  deleteAdminDocument,
} from "@/lib/api";
import { getToken, removeToken } from "@/lib/auth";

export default function AdminDocumentsPage() {
  const router = useRouter();

  const [documents, setDocuments] = useState<AdminDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [file, setFile] = useState<File | null>(null);
  const [institution, setInstitution] = useState("Banque Aurore");
  const [documentType, setDocumentType] = useState("");
  const [version, setVersion] = useState("2026.1");
  const [status, setStatus] = useState("active");
  const [fictional, setFictional] = useState(true);
  const [validFrom, setValidFrom] = useState("");
  const [validUntil, setValidUntil] = useState("");
  const [accessLevel, setAccessLevel] = useState<"PUBLIC" | "ROLE" | "PRIVATE">(
    "PUBLIC",
  );
  const [allowedRoles, setAllowedRoles] = useState("USER");
  const [allowedUsers, setAllowedUsers] = useState("");

  async function loadDocuments() {
    const token = getToken();

    if (!token) {
      router.replace("/login");
      return;
    }

    try {
      setLoading(true);
      setError("");

      const response = await getAdminDocuments(token);
      setDocuments(response.documents);
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "Impossible de charger les documents.";

      setError(message);

      if (message.toLowerCase().includes("token")) {
        removeToken();
        router.replace("/login");
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDocuments();
  }, []);

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!file) {
      setError("Sélectionne un fichier PDF.");
      return;
    }

    if (!documentType) {
      setError("Sélectionne un type de document.");
      return;
    }

    if (!validFrom) {
      setError("Renseigne la date de début de validité.");
      return;
    }

    if (validUntil && validFrom > validUntil) {
      setError("La date de début doit être antérieure à la date de fin.");
      return;
    }
    if (accessLevel === "ROLE" && !allowedRoles.trim()) {
      setError("Indique au moins un rôle autorisé.");
      return;
    }

    if (accessLevel === "PRIVATE" && !allowedUsers.trim()) {
      setError("Indique au moins un identifiant utilisateur.");
      return;
    }

    const token = getToken();

    if (!token) {
      router.replace("/login");
      return;
    }
    const formElement = event.currentTarget;
    try {
      setUploading(true);
      setError("");
      setSuccess("");

      await uploadAdminDocument(
        {
          file,
          institution,
          document_type: documentType,
          document_version: version,
          document_status: status,
          is_fictional: fictional,
          valid_from: validFrom || undefined,
          valid_until: validUntil || undefined,
          currency: "EUR",
          access_level: accessLevel,
          allowed_roles: accessLevel === "ROLE" ? allowedRoles : "",
          allowed_users: accessLevel === "PRIVATE" ? allowedUsers : "",
        },
        token,
      );

      setSuccess("Document importé et indexé avec succès.");
      setFile(null);

      formElement.reset();

      setInstitution("Banque Aurore");
      setDocumentType("");
      setVersion("2026.1");
      setStatus("active");
      setFictional(true);
      setValidFrom("");
      setValidUntil("");
      setAccessLevel("PUBLIC");
      setAllowedRoles("USER");
      setAllowedUsers("");

      await loadDocuments();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erreur pendant l'importation.",
      );
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(document: AdminDocument) {
    const confirmed = window.confirm(
      `Supprimer définitivement ${document.filename} ?`,
    );

    if (!confirmed) return;

    const token = getToken();

    if (!token) {
      router.replace("/login");
      return;
    }

    try {
      setDeletingId(document.document_id);
      setError("");
      setSuccess("");

      await deleteAdminDocument(document.document_id, token);

      setDocuments((previous) =>
        previous.filter((item) => item.document_id !== document.document_id),
      );

      setSuccess("Document supprimé avec succès.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erreur pendant la suppression.",
      );
    } finally {
      setDeletingId(null);
    }
  }

  function formatDate(value: string | null) {
    if (!value) return "—";
    return new Date(value).toLocaleDateString("fr-FR");
  }

  return (
    <main className="app-shell">
      <Sidebar
        activePage="documents"
        onLogout={() => {
          removeToken();
          router.replace("/login");
        }}
        userEmail="Administrateur"
      />

      <section className="main-area">
        <Topbar
          title="Gestion des documents"
          description="Administration de la base documentaire bancaire"
          badge="Administration"
          userEmail="Administrateur"
        />

        <div className="admin-documents-page">
          <div className="admin-documents-container">
            <header className="admin-documents-header">
              <div>
                <h1>Base documentaire</h1>
                <p>
                  Importez, consultez et gérez les documents utilisés par
                  l'assistant bancaire.
                </p>
              </div>

              <button
                type="button"
                className="admin-secondary-button"
                onClick={loadDocuments}
                disabled={loading}
              >
                {loading ? "Chargement..." : "Actualiser"}
              </button>
            </header>

            {error && <div className="admin-alert error">{error}</div>}

            {success && <div className="admin-alert success">{success}</div>}

            <section className="admin-stats">
              <div className="admin-stat-card">
                <span className="admin-stat-label">Documents indexés</span>
                <div className="admin-stat-value">{documents.length}</div>
              </div>

              <div className="admin-stat-card">
                <span className="admin-stat-label">Total des chunks</span>
                <div className="admin-stat-value">
                  {documents.reduce(
                    (total, document) =>
                      total + (Number(document.chunks_count) || 0),
                    0,
                  )}
                </div>
              </div>

              <div className="admin-stat-card">
                <span className="admin-stat-label">Documents fictifs</span>
                <div className="admin-stat-value">
                  {documents.filter((document) => document.is_fictional).length}
                </div>
              </div>
            </section>

            <section className="admin-panel">
              <div className="admin-panel-header">
                <div>
                  <h2>Importer un document</h2>
                  <p>Le PDF sera extrait, découpé, vectorisé et indexé.</p>
                </div>
              </div>

              <form onSubmit={handleUpload}>
                <div className="admin-form-grid">
                  <label className="admin-field full-width">
                    Fichier PDF
                    <input
                      type="file"
                      accept=".pdf,application/pdf"
                      onChange={(event) =>
                        setFile(event.target.files?.[0] ?? null)
                      }
                      required
                    />
                    <small>Maximum 20 Mo.</small>
                  </label>

                  <label className="admin-field">
                    Institution
                    <input
                      value={institution}
                      onChange={(event) => setInstitution(event.target.value)}
                      required
                    />
                  </label>

                  <label className="admin-field">
                    Type de document
                    <select
                      value={documentType}
                      onChange={(event) => setDocumentType(event.target.value)}
                      required
                    >
                      <option value="">Sélectionner un type</option>
                      <option value="tariff_brochure">
                        Brochure tarifaire
                      </option>
                      <option value="internal_guide">Guide interne</option>
                      <option value="product_sheet">Fiche produit</option>
                      <option value="procedure">Procédure bancaire</option>
                      <option value="terms_conditions">
                        Conditions générales
                      </option>
                      <option value="other">Autre</option>
                    </select>
                  </label>

                  <label className="admin-field">
                    Version
                    <input
                      value={version}
                      onChange={(event) => setVersion(event.target.value)}
                      required
                    />
                  </label>

                  <label className="admin-field">
                    Statut
                    <select
                      value={status}
                      onChange={(event) => setStatus(event.target.value)}
                    >
                      <option value="active">Actif</option>
                      <option value="expired">Expiré</option>
                      <option value="archived">Archivé</option>
                      <option value="superseded">Remplacé</option>
                      <option value="unknown">Inconnu</option>
                    </select>
                  </label>

                  <label className="admin-field">
                    Valide à partir du
                    <input
                      type="date"
                      value={validFrom}
                      onChange={(event) => setValidFrom(event.target.value)}
                      required
                    />
                  </label>

                  <label className="admin-field">
                    Valide jusqu'au
                    <input
                      type="date"
                      value={validUntil}
                      onChange={(event) => setValidUntil(event.target.value)}
                    />
                  </label>

                  <label className="admin-field">
                    Niveau d'accès
                    <select
                      value={accessLevel}
                      onChange={(event) =>
                        setAccessLevel(
                          event.target.value as "PUBLIC" | "ROLE" | "PRIVATE",
                        )
                      }
                    >
                      <option value="PUBLIC">PUBLIC</option>
                      <option value="ROLE">ROLE</option>
                      <option value="PRIVATE">PRIVATE</option>
                    </select>
                  </label>

                  {accessLevel === "ROLE" && (
                    <label className="admin-field">
                      Rôles autorisés
                      <input
                        value={allowedRoles}
                        onChange={(event) =>
                          setAllowedRoles(event.target.value)
                        }
                        placeholder="USER, ADMIN"
                      />
                      <small>Sépare les rôles par des virgules.</small>
                    </label>
                  )}

                  {accessLevel === "PRIVATE" && (
                    <label className="admin-field full-width">
                      Identifiants utilisateurs autorisés
                      <textarea
                        value={allowedUsers}
                        onChange={(event) =>
                          setAllowedUsers(event.target.value)
                        }
                        placeholder="UUID utilisateur 1, UUID utilisateur 2"
                        rows={2}
                      />
                      <small>Sépare les UUID par des virgules.</small>
                    </label>
                  )}

                  <label className="admin-checkbox">
                    <input
                      type="checkbox"
                      checked={fictional}
                      onChange={(event) => setFictional(event.target.checked)}
                    />
                    Document fictif / pédagogique
                  </label>
                </div>

                <button
                  type="submit"
                  className="admin-primary-button"
                  disabled={uploading}
                >
                  {uploading ? "Indexation en cours..." : "Importer et indexer"}
                </button>
              </form>
            </section>

            <section className="admin-panel">
              <div className="admin-panel-header">
                <div>
                  <h2>Documents disponibles</h2>
                  <p>{documents.length} document(s) enregistré(s)</p>
                </div>
              </div>

              {loading ? (
                <p className="admin-loading">Chargement des documents...</p>
              ) : documents.length === 0 ? (
                <p className="admin-empty">Aucun document disponible.</p>
              ) : (
                <div className="admin-table-wrapper">
                  <table className="admin-documents-table">
                    <thead>
                      <tr>
                        <th>Document</th>
                        <th>Version</th>
                        <th>Statut</th>
                        <th>Accès</th>
                        <th>Chunks</th>
                        <th>Validité</th>
                        <th>Actions</th>
                      </tr>
                    </thead>

                    <tbody>
                      {documents.map((document) => (
                        <tr key={document.document_id}>
                          <td>
                            <div className="admin-document-name">
                              {document.filename}
                            </div>
                            <div className="admin-document-meta">
                              {document.institution}
                              {document.is_fictional ? " · Fictif" : ""}
                            </div>
                          </td>

                          <td>{document.document_version || "—"}</td>

                          <td>
                            <span
                              className={`admin-status ${
                                document.document_status
                              }`}
                            >
                              {document.document_status}
                            </span>
                          </td>

                          <td>
                            <span
                              className={`admin-status ${document.access_level.toLowerCase()}`}
                            >
                              {document.access_level}
                            </span>
                          </td>

                          <td>{document.chunks_count}</td>

                          <td>
                            {formatDate(document.valid_from)}
                            {" → "}
                            {formatDate(document.valid_until)}
                          </td>

                          <td>
                            <button
                              type="button"
                              className="admin-danger-button"
                              onClick={() => handleDelete(document)}
                              disabled={deletingId === document.document_id}
                            >
                              {deletingId === document.document_id
                                ? "Suppression..."
                                : "Supprimer"}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        </div>
      </section>
    </main>
  );
}
