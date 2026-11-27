
import unicodedata


def normalize_text(text: str) -> str:
    """
    Normalise un texte :
    - minuscules
    - suppression des accents
    - suppression des espaces inutiles
    """
    text = text.casefold()
    text = unicodedata.normalize("NFD", text)

    text = "".join(
        char
        for char in text
        if unicodedata.category(char) != "Mn"
    )

    return " ".join(text.split())



def is_tariff_question(question: str) -> bool:
    normalized = normalize_text(question)

    tariff_terms = {
        "tarif",
        "tarifs",
        "prix",
        "cout",
        "coute",
        "frais",
        "cotisation",
        "cotisations",
        "commission",
        "commissions",
        "gratuit",
        "gratuite",
        "payant",
        "payante",
        "tenue de compte",
    }

    return any(
        term in normalized
        for term in tariff_terms
    )

def expand_question_tokens(tokens: set[str]) -> set[str]:
    """
    Ajoute des synonymes contrôlés aux termes de la question.
    """

    synonyms = {
        "bancaire": {"carte"},
        "perdue": {"perte"},
        "volee": {"vol"},
        "opposition": {"bloquer"},
    }

    expanded_tokens = set(tokens)

    for token in tokens:
        expanded_tokens.update(synonyms.get(token, set()))

    return expanded_tokens

def parse_structured_content(content: str) -> dict[str, str]:
    """
    Extrait les paires clé-valeur d'un chunk tabulaire.

    Exemple :
        Compte : Compte Essentiel
        Tenue de compte (par mois) : 1,50 EUR

    Résultat :
        {
            "Compte": "Compte Essentiel",
            "Tenue de compte (par mois)": "1,50 EUR"
        }
    """
    if not isinstance(content, str) or not content.strip():
        return {}

    fields = {}

    for line in content.splitlines():
        line = line.strip()

        if not line or ":" not in line:
            continue

        key, separator, value = line.partition(":")

        key = key.strip()
        value = value.strip()

        if not separator or not key or not value:
            continue

        fields[key] = value

    return fields


def find_matching_field(
    question: str,
    fields: dict[str, str]
) -> tuple[str, str] | None:
    """
    Recherche un champ pertinent dans les données extraites.

    Première version :
    - frais de tenue de compte mensuels
    """

    normalized_question = normalize_text(question)

    for field_name, value in fields.items():

        normalized_field = normalize_text(field_name)

        if normalized_field == "section":
            continue

        # Recherche des frais de tenue de compte
        if (
            "tenue de compte" in normalized_field
            and "compte" in normalized_question
            and (
                "mois" in normalized_question
                or "mensuel" in normalized_question
                or "cout" in normalized_question
                or "combien" in normalized_question
            )
        ):
            return field_name, value

    return None


def extract_structured_data(
    question: str,
    fields: dict[str, str]
) -> dict | None:
    """
    Identifie précisément l'entité recherchée
    et extrait les tarifs associés.
    """

    normalized_question = normalize_text(question)

    stop_words = {
        "combien", "coute", "cout", "quel", "quelle",
        "est", "le", "la", "les", "un", "une", "des",
        "de", "du", "en", "pour", "par", "sur", "et",
        "ou", "au", "aux", "tarif", "prix", "frais"
    }

    question_tokens = {
        token
        for token in normalized_question.split()
        if token not in stop_words
    }

    question_tokens = expand_question_tokens(question_tokens)

    entity_fields = {
        "compte",
        "type de virement",
        "service",
        "operation"
    }

    # Termes qui distinguent les opérations bancaires
    discriminating_terms = {
        "classique",
        "instantane",
        "international",
        "agence",
        "ligne",
        "sepa"
    }

    matched_entity = None

    for key, value in fields.items():

        normalized_key = normalize_text(key)

        if normalized_key not in entity_fields:
            continue

        normalized_value = normalize_text(value)

        entity_tokens = {
            token
            for token in normalized_value.split()
            if token not in stop_words
        }

        if not entity_tokens:
            continue

        # Vérifier les termes discriminants
        question_specific = (
            question_tokens & discriminating_terms
        )

        entity_specific = (
            entity_tokens & discriminating_terms
        )

        if question_specific != entity_specific:
            continue

        overlap = question_tokens.intersection(entity_tokens)

        coverage = len(overlap) / len(entity_tokens)

        if coverage >= 0.5:
            matched_entity = {
                "field": key,
                "value": value
            }
            break

    if matched_entity is None:
        return None

    # Extraction des tarifs associés à l'entité
    plan_names = {
        "essentiel",
        "confort",
        "premium"
    }

    tariffs = []

    for key, value in fields.items():

        normalized_key = normalize_text(key)

        if normalized_key in plan_names:
            tariffs.append({
                "label": key,
                "value": value
            })

        elif normalized_key == "tarif":
            tariffs.append({
                "label": key,
                "value": value
            })

        elif "tenue de compte" in normalized_key:
            tariffs.append({
                "label": key,
                "value": value
            })

        elif "cotisation" in normalized_key:
            if "cotisation" in normalize_text(question):
                tariffs.append({
                    "label": key,
                    "value": value
                })

    if not tariffs:
        return None

    return {
        "entity": matched_entity,
        "tariffs": tariffs
    }

import re


def extract_source_blocks(context: str) -> list[dict]:
    """
    Sépare le contexte en blocs associés à leurs identifiants de source.
    """

    pattern = (
        r"\[SOURCE_ID:\s*(S\d+)\]\s*"
        r".*?\[CONTENT\]\s*"
        r"(.*?)(?=\n\[SOURCE_ID:|\Z)"
    )

    matches = re.finditer(pattern, context, re.DOTALL)

    return [
        {
            "source_id": match.group(1),
            "content": match.group(2).strip()
        }
        for match in matches
    ]
def get_structured_document_warnings(
    sources: list[dict]
) -> list[str]:

    warnings = []

    for source in sources:

        if source.get("is_fictional") is True:
            warnings.append(
                "Le document utilisé est fictif et sert uniquement "
                "à la démonstration."
            )

        if source.get("document_status") == "expired":
            warnings.append(
                "Le document utilisé est expiré. "
                "Ses informations ne permettent pas de confirmer "
                "les conditions actuellement applicables."
            )

    return list(dict.fromkeys(warnings))

def build_structured_answer(
    question: str,
    context_data: dict
) -> dict | None:
    """
    Construit une réponse déterministe à partir des chunks tabulaires.

    Retourne None si aucune donnée structurée pertinente
    ne permet de répondre.
    """

    context = context_data.get("context", "")
    sources = context_data.get("sources", [])
    if not is_tariff_question(question):
        return None

    if not context.strip() or not sources:
        return None


    source_mapping = {
        source["source_id"]: source
        for source in sources
        if source.get("source_id")
    }

    source_blocks = extract_source_blocks(context)

    for block in source_blocks:

        source_id = block["source_id"]
        source = source_mapping.get(source_id)

        if source is None:
            continue

        content = block["content"]
        fields = parse_structured_content(content)

        result = extract_structured_data(question, fields)

        if result is None:
            continue

        entity = result["entity"]
        tariffs = result["tariffs"]

        # Construction de la réponse

        tariff_details = []

        for tariff in tariffs:
            label = normalize_text(tariff["label"])
            value = tariff["value"]

            if "tenue de compte" in label:
                detail = (
                    f"Les frais de tenue du "
                    f"{entity['value']} sont de {value} par mois"
                )

            elif label in {"essentiel", "confort", "premium"}:
                detail = f"{tariff['label']} : {value}"

            elif "tarif" in label or "frais" in label:
                detail = f"{tariff['label']} : {value}"

            else:
                detail = f"{tariff['label']} : {value}"

            tariff_details.append(detail)

        if len(tariff_details) == 1:
            answer = tariff_details[0] + "."
        else:
            answer = (
                f"{entity['value']} : "
                + "; ".join(tariff_details)
                + "."
            )


        # Citation documentaire
        answer += (
            f" [Source : {source['source']}, "
            f"page {source['page']}]"
        )

        # Avertissements documentaires
        warnings = get_structured_document_warnings([source])

        if warnings:
            answer += "\n\n⚠️ AVERTISSEMENT :\n"
            answer += "\n".join(
                f"- {warning}"
                for warning in warnings
            )

        return {
            "answer": answer,
            "sources": [source],
            "citation_missing": False,
            "invalid_citations": [],
            "warnings": warnings,
            "generation_method": "structured"
        }

    return None
