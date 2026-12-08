import re

FRENCH_STOP_WORDS = frozenset(
    {
        "quel",
        "quelle",
        "quelles",
        "quels",
        "est",
        "sont",
        "etre",
        "avoir",
        "le",
        "la",
        "les",
        "de",
        "du",
        "des",
        "un",
        "une",
        "en",
        "pour",
        "par",
        "au",
        "aux",
        "et",
        "ou",
        "dans",
        "sur",
        "avec",
        "ce",
        "cet",
        "cette",
        "ces",
        "qui",
        "que",
        "quoi",
        "dont",
        "comment",
        "combien",
        "mon",
        "ma",
        "mes",
        "ton",
        "ta",
        "tes",
        "son",
        "sa",
        "ses",
        "notre",
        "nos",
        "votre",
        "vos",
        "leur",
        "leurs",
        "je",
        "tu",
        "il",
        "elle",
        "nous",
        "vous",
        "ils",
        "elles",
        "me",
        "te",
        "se",
        "y",
        "ne",
        "pas",
        "plus",
        "moins",
        "comme",
    }
)


def build_lexical_query(question: str) -> str:
    """Build a relaxed full-text query from meaningful question terms."""
    if not question or not question.strip():
        raise ValueError("question must not be empty.")

    tokens = re.findall(r"[^\W_]+", question.casefold(), flags=re.UNICODE)

    terms = list(
        dict.fromkeys(
            token for token in tokens if len(token) > 2 and token not in FRENCH_STOP_WORDS
        )
    )

    if not terms:
        return question.strip()

    return " OR ".join(terms)
