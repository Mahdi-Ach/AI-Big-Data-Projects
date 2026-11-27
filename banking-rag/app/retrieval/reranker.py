from sentence_transformers import CrossEncoder
import re
import unicodedata
MODEL_NAME = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"

def normalize_text(text: str) -> str:
    text = text.casefold()

    text = unicodedata.normalize("NFD", text)
    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    )

    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def calculate_lexical_bonus(
    question: str,
    content: str
) -> float:

    stop_words = {
        "combien", "coute", "cout", "quel", "quelle",
        "est", "le", "la", "les", "un", "une", "des",
        "de", "du", "d", "en", "pour", "par", "sur",
        "et", "ou", "au", "aux"
    }

    question_tokens = set(normalize_text(question).split())
    content_tokens = set(normalize_text(content).split())

    important_tokens = question_tokens - stop_words

    if not important_tokens:
        return 0.0

    matched_tokens = important_tokens & content_tokens

    coverage = len(matched_tokens) / len(important_tokens)

    bonus = coverage * 2.0

    # Bonus supplémentaire si tous les termes importants
    # sont présents dans le même chunk.
    if coverage == 1.0:
        bonus += 4.0

    return bonus
def calculate_exact_match_bonus(
    question: str,
    content: str
) -> float:

    normalized_question = normalize_text(question)
    normalized_content = normalize_text(content)

    bonus = 0.0

    # Les caractéristiques discriminantes
    # doivent apparaître dans le chunk.
    important_phrases = [
        "sepa classique",
        "en ligne",
        "en agence",
        "international",
        "instantane"
    ]

    for phrase in important_phrases:
        if phrase in normalized_question:
            if phrase in normalized_content:
                bonus += 3.0
            else:
                bonus -= 2.0

    return bonus
class Reranker:

    def __init__(self):
        self.model = CrossEncoder(
            MODEL_NAME,
            max_length=512,
            device="cpu"
        )

    def rerank(
        self,
        question: str,
        results: list[dict],
        top_k: int = 5
    ) -> list[dict]:

        if not results:
            return []

        pairs = [
            (question, result["chunk"]["content"])
            for result in results
        ]

        scores = self.model.predict(
            pairs,
            batch_size=8,
            show_progress_bar=False
        )

        reranked_results = []

        for result, score in zip(results, scores):

            chunk = result["chunk"]
            content = chunk["content"]

            lexical_bonus = 0.0

            if chunk.get("metadata", {}).get("chunk_type") == "table":
                lexical_bonus = calculate_lexical_bonus(
                    question,
                    content
                )

            exact_bonus = 0.0

            if chunk.get("metadata", {}).get("chunk_type") == "table":
                exact_bonus = calculate_exact_match_bonus(
                    question,
                    content
                )

            final_score = (
                float(score)
                + lexical_bonus
                + exact_bonus
            )

            reranked_results.append({
                **result,
                "rerank_score": final_score,
                "cross_encoder_score": float(score),
                "lexical_bonus": lexical_bonus,
                "exact_bonus": exact_bonus,
            })
        for item in reranked_results:
            print("\n--- SCORES RERANKING ---")
            print("CrossEncoder :", item["cross_encoder_score"])
            print("Bonus lexical :", item["lexical_bonus"])
            print("Bonus exact :", item["exact_bonus"])
            print("Score final :", item["rerank_score"])
        reranked_results.sort(
            key=lambda item: item["rerank_score"],
            reverse=True
        )

        return reranked_results[:top_k]