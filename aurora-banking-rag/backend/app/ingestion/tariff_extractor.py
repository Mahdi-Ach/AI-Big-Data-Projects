import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from app.ingestion.chunker import IngestionChunk
from app.models.enums import PricingType, TariffValidityStatus


@dataclass(frozen=True)
class ExtractedTariff:
    """Intermediate representation of an extracted banking tariff."""

    service_key: str
    service_name: str
    value_text: str
    pricing_type: PricingType
    amount: Decimal | None = None
    currency: str | None = None
    components: list[dict[str, Any]] = field(default_factory=list)
    conditions: dict[str, Any] = field(default_factory=dict)
    effective_from: date | None = None
    effective_until: date | None = None
    validity_status: TariffValidityStatus = TariffValidityStatus.UNKNOWN


class TariffExtractor:
    """Extract structured tariffs from table ingestion chunks."""

    AMOUNT_PATTERN = re.compile(
        r"(?<!\w)(\d[\d\s]*(?:[,.]\d{1,4})?)(?!\w)"
    )

    CURRENCY_PATTERN = re.compile(
        r"\b(EUR|USD|GBP|CHF)\b|€|\$|£",
        re.IGNORECASE,
    )

    FOOTNOTE_MARKER_PATTERN = re.compile(r"[*†‡§]$")

    CONDITIONAL_KEYWORDS = (
        "puis",
        "selon",
        "a partir",
        "à partir",
        "par mois",
        "par an",
        "sous reserve",
        "sous réserve",
    )
    MONTHS = {
        "janvier": 1,
        "fevrier": 2,
        "mars": 3,
        "avril": 4,
        "mai": 5,
        "juin": 6,
        "juillet": 7,
        "aout": 8,
        "septembre": 9,
        "octobre": 10,
        "novembre": 11,
        "decembre": 12,
    }

    VALIDITY_PERIOD_PATTERN = re.compile(
        r"\bdu\s+(1er|\d{1,2})\s+([a-z]+)\s+(\d{4})"
        r"\s+au\s+(\d{1,2})\s+([a-z]+)\s+(\d{4})\b",
        re.IGNORECASE,
    )

    @classmethod
    def extract_validity_period(
        cls,
        text: str,
    ) -> tuple[date | None, date | None]:
        """Extract an explicit French validity period from document text."""
        normalized_text = cls._normalize(text)
        match = cls.VALIDITY_PERIOD_PATTERN.search(normalized_text)

        if match is None:
            return None, None

        start_day, start_month, start_year, end_day, end_month, end_year = (
            match.groups()
        )

        start_month_number = cls.MONTHS.get(start_month)
        end_month_number = cls.MONTHS.get(end_month)

        if start_month_number is None or end_month_number is None:
            return None, None

        try:
            effective_from = date(
                int(start_year),
                start_month_number,
                1 if start_day == "1er" else int(start_day),
            )
            effective_until = date(
                int(end_year),
                end_month_number,
                int(end_day),
            )
        except ValueError:
            return None, None

        if effective_until < effective_from:
            return None, None

        return effective_from, effective_until

    def extract(
        self,
        chunk: IngestionChunk,
        effective_from: date | None = None,
        effective_until: date | None = None,
    ) -> list[ExtractedTariff]:
        """Extract tariffs while preserving non-tariff table information."""
        if chunk.content_type.value != "table":
            return []

        headers = chunk.metadata.get("headers")
        rows = chunk.metadata.get("rows")
        footnotes = chunk.metadata.get("footnotes", [])

        if not isinstance(headers, list) or not isinstance(rows, list):
            return []

        if not all(isinstance(header, str) for header in headers):
            return []

        if not isinstance(footnotes, list):
            footnotes = []

        normalized_headers = [self._normalize(header) for header in headers]
        first_header = normalized_headers[0] if normalized_headers else ""

        is_account_table = first_header in {"compte", "offre", "formule"}

        if is_account_table and len(headers) >= 2:
            tariff_indexes = [1]
            service_name = self._clean_service_name(headers[1])
        else:
            tariff_indexes = [
                index
                for index, header in enumerate(normalized_headers[1:], start=1)
                if self._is_tariff_header(header)
            ]

            # Tables with offer columns such as Essentiel, Confort, Premium.
            if not tariff_indexes:
                tariff_indexes = list(range(1, len(headers)))

            service_name = ""

        tariffs: list[ExtractedTariff] = []

        for row in rows:
            if isinstance(row, str):
                values = [value.strip() for value in row.split(" | ")]
            elif isinstance(row, list):
                values = [str(value).strip() for value in row]
            else:
                continue

            if len(values) != len(headers) or len(values) < 2:
                continue

            row_service_name = (
                service_name
                if is_account_table
                else self._clean_service_name(values[0])
            )

            if not row_service_name:
                continue

            row_text = " ".join(values)

            for tariff_index in tariff_indexes:
                value_text = values[tariff_index]

                if not value_text:
                    continue

                conditions: dict[str, Any] = {}
                normalized_row = self._normalize(values[0])

                cheque_threshold = re.search(
                    r"(?:cheque de moins de|montant inferieur a) "
                    r"(\d+(?:[,.]\d+)?)\s*eur",
                    normalized_row,
                )

                if cheque_threshold:
                    conditions["cheque_amount"] = {
                        "operator": "less_than",
                        "amount": cheque_threshold.group(1).replace(",", "."),
                        "currency": "EUR",
                    }

                cheque_threshold = re.search(
                    r"(?:cheque de|montant de) "
                    r"(\d+(?:[,.]\d+)?)\s*eur ou plus",
                    normalized_row,
                )

                if cheque_threshold:
                    conditions["cheque_amount"] = {
                        "operator": "greater_than_or_equal",
                        "amount": cheque_threshold.group(1).replace(",", "."),
                        "currency": "EUR",
                    }
                if is_account_table:
                    conditions["offer"] = values[0]

                elif not self._is_tariff_header(normalized_headers[tariff_index]):
                    conditions["offer"] = headers[tariff_index]

                # Preserve all non-tariff columns as conditions or metadata.
                for index, header in enumerate(normalized_headers):
                    if index == 0 or index == tariff_index:
                        continue

                    condition_key = self._condition_key(header)
                    if condition_key:
                        conditions[condition_key] = values[index]

                matching_footnotes = self._matching_footnotes(
                    row_text,
                    footnotes,
                )

                if matching_footnotes:
                    conditions["footnotes"] = matching_footnotes

                pricing_type, amount, currency = self._parse_value(value_text)
                components = self._parse_components(value_text)

                if components:
                    pricing_type = PricingType.OTHER
                    amount = None
                    currency = None

                cap = self._extract_cap(value_text)
                if cap is not None:
                    conditions["cap"] = cap

                tariffs.append(
                    ExtractedTariff(
                        service_key=self._make_service_key(row_service_name),
                        service_name=row_service_name,
                        value_text=value_text,
                        pricing_type=pricing_type,
                        amount=amount,
                        currency=currency,
                        components=components,
                        conditions=conditions,
                        effective_from=effective_from,
                        effective_until=effective_until,
                        validity_status=(
                            TariffValidityStatus.CONFIRMED
                            if effective_from is not None and effective_until is not None
                            else TariffValidityStatus.UNKNOWN
                        ),
                    )
                )

        return tariffs

    @staticmethod
    def _is_tariff_header(header: str) -> bool:
        keywords = (
            "tarif",
            "prix",
            "cotisation",
            "frais",
            "commission",
            "montant",
            "cout",
            "cout",
            "tenue de compte",
            "taux",
        )
        return any(keyword in header for keyword in keywords)

    @staticmethod
    def _condition_key(header: str) -> str:
        if "carte incluse" in header:
            return "card_included"
        if "type de debit" in header:
            return "debit_type"
        if "condition" in header:
            return "requirements"
        if "remarque" in header:
            return "remark"
        if "plafond" in header:
            return "limit"

        return ""

    @staticmethod
    def _normalize(value: str) -> str:
        normalized = unicodedata.normalize("NFKD", value)
        normalized = "".join(
            character
            for character in normalized
            if not unicodedata.combining(character)
        )
        return normalized.lower().strip()

    def _make_service_key(self, service_name: str) -> str:
        normalized = self._normalize(service_name)
        normalized = re.sub(r"[^a-z0-9]+", "_", normalized)
        return normalized.strip("_")[:255]

    def _clean_service_name(self, value: str) -> str:
        cleaned = self.FOOTNOTE_MARKER_PATTERN.sub("", value.strip())
        cleaned = re.sub(r"\s+", " ", cleaned)

        # Remove explanatory units from column headings.
        cleaned = re.sub(r"\s*\([^)]*\)\s*$", "", cleaned)

        return cleaned.strip(" :")

    def _parse_value(
        self,
        value_text: str,
    ) -> tuple[PricingType, Decimal | None, str | None]:
        normalized = self._normalize(value_text)

        if "gratuit" in normalized or normalized == "offert":
            if "puis" not in normalized:
                return PricingType.FREE, None, None

        currency_match = self.CURRENCY_PATTERN.search(value_text)
        currency: str | None = None

        if currency_match:
            currency_value = currency_match.group(0).upper()
            currency = {
                "€": "EUR",
                "$": "USD",
                "£": "GBP",
            }.get(currency_value, currency_value)

        # A percentage is intrinsically a percentage-based tariff.
        if "%" in value_text:
            amount_match = self.AMOUNT_PATTERN.search(value_text)
            amount = None

            if amount_match:
                raw_amount = re.sub(r"\s+", "", amount_match.group(1))
                raw_amount = raw_amount.replace(",", ".")
                try:
                    amount = Decimal(raw_amount)
                except InvalidOperation:
                    pass

            return PricingType.PERCENTAGE, amount, None

        # "X free operations, then Y EUR" is conditional pricing.
        if "puis" in normalized:
            conditional_part = re.split(
                r"\bpuis\b",
                value_text,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[1]

            amount_match = self.AMOUNT_PATTERN.search(conditional_part)
            amount = None

            if amount_match:
                raw_amount = re.sub(r"\s+", "", amount_match.group(1))
                raw_amount = raw_amount.replace(",", ".")
                try:
                    amount = Decimal(raw_amount)
                except InvalidOperation:
                    pass

            return PricingType.CONDITIONAL, amount, currency

        amount_match = self.AMOUNT_PATTERN.search(value_text)
        amount = None

        if amount_match:
            raw_amount = re.sub(r"\s+", "", amount_match.group(1))
            raw_amount = raw_amount.replace(",", ".")

            try:
                amount = Decimal(raw_amount)
            except InvalidOperation:
                pass

        if amount is not None:
            return PricingType.FIXED, amount, currency

        return PricingType.OTHER, None, currency

    def _parse_components(
        self,
        value_text: str,
    ) -> list[dict[str, Any]]:
        """Extract numeric and textual components from a compound tariff."""
        parts = re.split(r"\s*\+\s*", value_text)

        if len(parts) < 2:
            return []

        components: list[dict[str, Any]] = []
        has_numeric_component = False

        for part in parts:
            amount_match = self.AMOUNT_PATTERN.search(part)

            if amount_match is None:
                components.append(
                    {
                        "pricing_type": PricingType.OTHER.value,
                        "value_text": part.strip(),
                    }
                )
                continue

            raw_amount = re.sub(r"\s+", "", amount_match.group(1))
            raw_amount = raw_amount.replace(",", ".")

            try:
                amount = Decimal(raw_amount)
            except InvalidOperation:
                components.append(
                    {
                        "pricing_type": PricingType.OTHER.value,
                        "value_text": part.strip(),
                    }
                )
                continue

            if "%" in part:
                pricing_type = PricingType.PERCENTAGE
                currency = None
            else:
                pricing_type = PricingType.FIXED
                currency_match = self.CURRENCY_PATTERN.search(part)

                if currency_match is None:
                    components.append(
                        {
                            "pricing_type": PricingType.OTHER.value,
                            "value_text": part.strip(),
                        }
                    )
                    continue

                currency_value = currency_match.group(0).upper()
                currency = {
                    "€": "EUR",
                    "$": "USD",
                    "£": "GBP",
                }.get(currency_value, currency_value)

            components.append(
                {
                    "pricing_type": pricing_type.value,
                    "amount": str(amount),
                    "currency": currency,
                }
            )
            has_numeric_component = True

        return components if has_numeric_component and len(components) >= 2 else []

    def _extract_cap(
        self,
        value_text: str,
    ) -> dict[str, Any] | None:
        """Extract a monetary cap from a tariff description."""
        match = re.search(
            r"\b(?:plafonne[e]?|limite[e]?)\s+a\s*"
            r"(\d[\d\s]*(?:[,.]\d{1,4})?)\s*"
            r"(EUR|USD|GBP|CHF|€|\$|£)?"
            r"(?:\s+par\s+(jour|semaine|mois|an))?",
            value_text,
            flags=re.IGNORECASE,
        )

        if match is None:
            return None

        raw_amount = re.sub(r"\s+", "", match.group(1))
        raw_amount = raw_amount.replace(",", ".")

        try:
            amount = Decimal(raw_amount)
        except InvalidOperation:
            return None

        currency_value = match.group(2)
        currency = None

        if currency_value:
            currency_value = currency_value.upper()
            currency = {
                "€": "EUR",
                "$": "USD",
                "£": "GBP",
            }.get(currency_value, currency_value)

        cap: dict[str, Any] = {
            "amount": str(amount),
            "currency": currency,
        }

        period = match.group(3)
        if period:
            cap["period"] = period.lower()

        return cap

    @staticmethod
    def _matching_footnotes(
        row_text: str,
        footnotes: list[Any],
    ) -> list[str]:
        matching: list[str] = []

        for footnote in footnotes:
            if not isinstance(footnote, dict):
                continue

            marker = footnote.get("marker")
            note_text = footnote.get("text")

            if (
                isinstance(marker, str)
                and isinstance(note_text, str)
                and marker in row_text
            ):
                matching.append(note_text)

        return matching
