
import re



def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 80
) -> list[str]:
    """
    Découpe le texte en conservant les paragraphes,
    sans couper les mots.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size doit être positif.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap invalide.")

    paragraphs = [
        paragraph.strip()
        for paragraph in text.splitlines()
        if paragraph.strip()
    ]

    chunks = []
    current = ""

    def split_long_paragraph(paragraph: str) -> list[str]:
        words = paragraph.split()
        parts = []
        current_part = ""

        for word in words:
            candidate = (
                f"{current_part} {word}"
                if current_part else word
            )

            if len(candidate) > chunk_size:
                if current_part:
                    parts.append(current_part)

                if len(word) > chunk_size:
                    raise ValueError(
                        "Un mot dépasse la taille maximale du chunk."
                    )

                current_part = word
            else:
                current_part = candidate

        if current_part:
            parts.append(current_part)

        return parts

    for paragraph in paragraphs:

        parts = split_long_paragraph(paragraph)

        for part in parts:
            separator = "\n" if current else ""
            candidate = current + separator + part

            if len(candidate) <= chunk_size:
                current = candidate
                continue

            if current:
                chunks.append(current)

            # Reprendre le contexte précédent avec des mots entiers
            overlap_words = []
            length = 0

            for word in reversed(current.split()):
                added_length = len(word) + (
                    1 if overlap_words else 0
                )

                if length + added_length > overlap:
                    break

                overlap_words.insert(0, word)
                length += added_length

            context = " ".join(overlap_words)

            if context:
                candidate = context + "\n" + part
            else:
                candidate = part

            current = candidate

    if current:
        chunks.append(current)

    return chunks


def chunk_table(item: dict) -> list[dict]:
    """
    Transforme chaque ligne d'un tableau en chunk textuel autonome.
    """

    rows = item["content"]

    if not rows:
        return []

    headers = rows[0]
    chunks = []

    for row in rows[1:]:

        if not any(row):
            continue

        content_lines = []

        section = item["metadata"].get("section")

        if section:
            content_lines.append(f"Section : {section}")

        for header, value in zip(headers, row):
            if value:
                content_lines.append(f"{header} : {value}")

        chunks.append({
            "content": "\n".join(content_lines),
            "metadata": {
                **item["metadata"],
                "row_index": len(chunks) + 1
            }
        })

    return chunks


def create_chunks(
    items: list[dict],
    chunk_size: int = 500,
    overlap: int = 80
) -> list[dict]:
    """
    Applique la stratégie adaptée à chaque type de contenu.
    """

    all_chunks = []

    for item in items:

        if item["content_type"] == "text":

            text_chunks = chunk_text(
                item["content"],
                chunk_size,
                overlap
            )

            for index, content in enumerate(text_chunks, start=1):
                all_chunks.append({
                    "content": content,
                    "metadata": {
                        **item["metadata"],
                        "chunk_type": "text",
                        "chunk_index": index
                    }
                })

        elif item["content_type"] == "table":

            table_chunks = chunk_table(item)

            for chunk in table_chunks:
                chunk["metadata"]["chunk_type"] = "table"
                all_chunks.append(chunk)

    return all_chunks
