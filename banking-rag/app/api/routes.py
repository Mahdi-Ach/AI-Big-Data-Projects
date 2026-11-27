import traceback
from uuid import UUID
from app.database.repositories import list_documents, delete_document
from fastapi import APIRouter, HTTPException, Depends
from app.assistant import BankingAssistant
from app.api.schemas import ChatRequest, ChatResponse
from app.security.dependencies import get_current_user, require_admin
from app.database.conversation_repository import (
    create_conversation,
    get_conversation,
    list_conversations,
    add_message,
    get_messages,
    delete_conversation
)
import re
import uuid
from datetime import date
from pathlib import Path

from fastapi import (
    APIRouter,
    HTTPException,
    Depends,
    UploadFile,
    File,
    Form,
)
from app.ingestion.pipeline import ingest_pdf
router = APIRouter()

assistant = BankingAssistant()


@router.get("/health")
def health():
    return {
        "status": "ok",
        "service": "Banking Knowledge Assistant"
    }


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):
    if request.document_mode not in {"all", "current", "historical"}:
        raise HTTPException(
            status_code=400,
            detail="Mode documentaire invalide."
        )

    user_id = current_user["user_id"]

    try:
        # 1. Vérifier ou créer la conversation
        if request.conversation_id:
            conversation = get_conversation(
                str(request.conversation_id),
                user_id
            )

            if conversation is None:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation introuvable."
                )

            conversation_id = conversation["id"]

        else:
            title = request.question.strip()[:80]

            conversation = create_conversation(
                user_id=user_id,
                title=title
            )

            conversation_id = conversation["id"]

        # 2. Enregistrer la question
        add_message(
            conversation_id=conversation_id,
            role="USER",
            content=request.question
        )

        # 3. Exécuter le RAG
        result = assistant.ask(
            question=request.question,
            document_mode=request.document_mode,
            reference_date=request.reference_date,
            user_id=user_id,
            user_role=current_user["role"]
        )

        # 4. Enregistrer la réponse
        add_message(
            conversation_id=conversation_id,
            role="ASSISTANT",
            content=result["answer"],
            sources=result.get("sources", []),
            warnings=result.get("warnings", [])
        )

        # 5. Retourner la réponse
        return {
            **result,
            "conversation_id": conversation_id
        }

    except HTTPException:
        raise

    except Exception as e:
        print("\n========== ERREUR API CHAT ==========")
        traceback.print_exc()
        print("=====================================")

        raise HTTPException(
            status_code=500,
            detail="Une erreur interne est survenue pendant le traitement."
        )


@router.get("/admin/test")
def admin_test(
    current_user: dict = Depends(require_admin)
):
    return {
        "message": "Accès administrateur autorisé.",
        "user_id": current_user["user_id"],
        "role": current_user["role"]
    }

@router.get("/admin/documents")
def get_admin_documents(
    current_user: dict = Depends(require_admin)
):
    try:
        documents = list_documents()

        return {
            "total": len(documents),
            "documents": documents
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Impossible de récupérer les documents."
        )

MAX_UPLOAD_SIZE = 20 * 1024 * 1024  # 20 MB

UPLOAD_DIR = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "raw"
    / "uploads"
)


@router.delete("/admin/documents/{document_id}")
def remove_admin_document(
    document_id: str,
    current_user: dict = Depends(require_admin)
):
    # Vérifier le format de l'identifiant SHA-256
    if not re.fullmatch(r"[a-fA-F0-9]{64}", document_id):
        raise HTTPException(
            status_code=400,
            detail="Identifiant de document invalide."
        )

    try:
        document = delete_document(document_id)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document introuvable."
            )

        # Supprimer le PDF uniquement s'il se trouve dans le dossier uploads
        filename = document["filename"]

        if filename:
            file_path = (UPLOAD_DIR / filename).resolve()

            if file_path.parent == UPLOAD_DIR.resolve():
                file_path.unlink(missing_ok=True)

        return {
            "message": "Document supprimé avec succès.",
            "document_id": document_id,
            "filename": filename
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erreur pendant la suppression du document."
        )

@router.post("/admin/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    institution: str = Form(...),
    document_type: str = Form(...),
    document_version: str = Form(...),
    document_status: str = Form("active"),
    is_fictional: bool = Form(False),
    valid_from: date | None = Form(None),
    valid_until: date | None = Form(None),
    replaced_by: str | None = Form(None),
    currency: str = Form("EUR"),
    access_level: str = Form("PUBLIC"),
    allowed_roles: str = Form(""),
    allowed_users: str = Form(""),
    current_user: dict = Depends(require_admin),
):
    if not file.filename:
        raise HTTPException(400, "Nom de fichier manquant.")

    original_name = file.filename.replace("\\", "/").split("/")[-1]

    if not original_name.lower().endswith(".pdf"):
        raise HTTPException(400, "Seuls les fichiers PDF sont acceptés.")

    if access_level not in {"PUBLIC", "ROLE", "PRIVATE"}:
        raise HTTPException(400, "Niveau d'accès invalide.")

    roles = [
        role.strip().upper()
        for role in allowed_roles.split(",")
        if role.strip()
    ]

    users = [
        user.strip()
        for user in allowed_users.split(",")
        if user.strip()
    ]

    try:
        users = [str(uuid.UUID(user)) for user in users]
    except ValueError:
        raise HTTPException(400, "Identifiant utilisateur invalide.")

    if access_level == "ROLE" and not roles:
        raise HTTPException(
            400,
            "Au moins un rôle doit être autorisé."
        )

    if access_level == "PRIVATE" and not users:
        raise HTTPException(
            400,
            "Au moins un utilisateur doit être autorisé."
        )

    if access_level == "PUBLIC":
        roles = []
        users = []

    content = file.file.read(MAX_UPLOAD_SIZE + 1)

    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(413, "Fichier trop volumineux (20 MB maximum).")

    if not content.startswith(b"%PDF-"):
        raise HTTPException(400, "Le fichier fourni n'est pas un PDF valide.")

    safe_name = re.sub(
        r"[^a-zA-Z0-9._-]",
        "_",
        original_name
    )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    stored_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{safe_name}"

    try:
        stored_path.write_bytes(content)

        metadata = {
            "institution": institution.strip(),
            "document_type": document_type.strip(),
            "document_version": document_version.strip(),
            "document_status": document_status.strip().lower(),
            "is_fictional": is_fictional,
            "source_type": "admin_upload",
            "valid_from": valid_from.isoformat() if valid_from else None,
            "valid_until": valid_until.isoformat() if valid_until else None,
            "replaced_by": replaced_by,
            "currency": currency,
            "access_level": access_level,
            "allowed_roles": roles,
            "allowed_users": users,
        }

        result = ingest_pdf(
            file_path=str(stored_path),
            document_metadata=metadata
        )

        return {
            "message": "Document importé et indexé avec succès.",
            **result,
            "access_level": access_level,
        }

    except ValueError as exc:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(400, detail=str(exc))

    except Exception:
        print("\n========== ERREUR INDEXATION DOCUMENT ==========")
        traceback.print_exc()
        print("================================================")

        stored_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Erreur interne pendant l'indexation du document."
        )

    finally:
        file.file.close()

@router.get("/conversations")
def conversations_list(
    current_user: dict = Depends(get_current_user)
):
    return list_conversations(current_user["user_id"])


@router.get("/conversations/{conversation_id}/messages")
def conversation_messages(
    conversation_id: UUID,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    conversation = get_conversation(
        str(conversation_id),
        user_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation introuvable."
        )

    return {
        "conversation_id": str(conversation_id),
        "messages": get_messages(
            str(conversation_id),
            user_id
        )
    }

@router.delete("/conversations/{conversation_id}")
def conversation_delete(
    conversation_id: UUID,
    current_user: dict = Depends(get_current_user)
):
    deleted = delete_conversation(
        str(conversation_id),
        current_user["user_id"]
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation introuvable."
        )

    return {"message": "Conversation supprimée avec succès."}