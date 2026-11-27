def build_context(
    reranked_results: list[dict],
    max_context_chars: int = 6000
) -> dict:

    context_parts = []
    sources = []
    current_size = 0

    for result in reranked_results:

        chunk = result["chunk"]
        metadata = chunk.get("metadata", {})

        source = metadata.get("source", "Source inconnue")
        page = chunk.get("page", metadata.get("page", "N/A"))
        section = chunk.get("section") or metadata.get("section", "N/A")

        document_status = metadata.get(
            "document_status", "unknown"
        )

        document_version = metadata.get(
            "document_version", "unknown"
        )

        valid_from = metadata.get("valid_from", "unknown")
        valid_until = metadata.get("valid_until", "unknown")

        is_fictional = metadata.get("is_fictional", False)

        content = chunk["content"]
        source_id = f"S{len(sources) + 1}"
        block = (
            f"[SOURCE_ID: {source_id}]\n"
            f"[SOURCE: {source}]\n"
            f"[PAGE: {page}]\n"
            f"[SECTION: {section}]\n"
            f"[DOCUMENT STATUS: {document_status}]\n"
            f"[VERSION: {document_version}]\n"
            f"[VALIDITY: {valid_from} to {valid_until}]\n"
            f"[FICTIONAL DOCUMENT: {is_fictional}]\n"
            f"[CONTENT]\n{content}\n"
        )

        if current_size + len(block) > max_context_chars:
            continue

        context_parts.append(block)
        current_size += len(block)

        sources.append({
            "source_id": source_id,
            "chunk_id": chunk["chunk_id"],
            "chunk_type": chunk.get(
                "chunk_type",
                metadata.get("chunk_type", "unknown")
            ),
            "rerank_score": result.get("rerank_score"),
            "cross_encoder_score": result.get("cross_encoder_score"),
            "source": source,
            "page": page,
            "section": section,
            "document_status": document_status,
            "document_version": document_version,
            "valid_from": valid_from,
            "valid_until": valid_until,
            "is_fictional": is_fictional
        })

    return {
        "context": "\n---\n".join(context_parts),
        "sources": sources,
        "context_size": current_size
    }