
import hashlib


REQUIRED_METADATA = [
    "source",
    "page",
    "institution",
    "is_fictional",
    "document_status",
    "document_version",
    "valid_from",
    "valid_until",
    "chunk_type",
    "document_id",
]


def validate_and_identify_chunks(chunks: list[dict]) -> list[dict]:
    prepared_chunks = []
    used_ids = set()

    for chunk in chunks:
        content = chunk.get("content")
        metadata = chunk.get("metadata", {})

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Un chunk contient un contenu vide ou invalide.")

        missing_fields = [
            field for field in REQUIRED_METADATA
            if field not in metadata
        ]

        if missing_fields:
            raise ValueError(
                f"Métadonnées manquantes : {missing_fields}"
            )

        document_id = metadata["document_id"]

        position = (
            metadata.get("chunk_index")
            if metadata["chunk_type"] == "text"
            else f"{metadata.get('table_number')}|{metadata.get('row_index')}"
        )

        unique_key = (
            f"{document_id}|{metadata['page']}|"
            f"{metadata['chunk_type']}|{position}|{content}"
        )

        chunk_id = hashlib.sha256(
            unique_key.encode("utf-8")
        ).hexdigest()

        if chunk_id in used_ids:
            raise ValueError(f"Chunk dupliqué : {chunk_id}")

        used_ids.add(chunk_id)

        prepared_chunks.append({
            "chunk_id": chunk_id,
            "content": content,
            "metadata": {
                **metadata,
                "document_id": document_id
            }
        })

    return prepared_chunks
