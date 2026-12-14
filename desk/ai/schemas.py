"""
Schemat Pydantic: "umowa" między naszą aplikacją a modelem AI.

Model MUSI zwrócić dokładnie takie pola. Odpowiedź modelu traktujemy jak
niezaufane dane z zewnątrz: zawsze ją walidujemy, a gdy się nie zgadza,
używamy bezpiecznego FALLBACK_ANALYSIS (patrz desk/ai/service.py).
"""

from typing import Literal

from pydantic import BaseModel, Field

# Te same wartości co w modelu Django (Inquiry.Category / Inquiry.Priority).
Category = Literal[
    "dostepnosc",
    "jazda_probna",
    "cena_negocjacje",
    "rozliczenie_zamiana",
    "finansowanie",
    "dokumenty_historia",
    "reklamacja",
    "inne",
]
Priority = Literal["niski", "sredni", "wysoki"]


class InquiryAnalysis(BaseModel):
    """Wynik analizy jednego zapytania klienta."""

    category: Category = Field(description="Kategoria zapytania.")
    priority: Priority = Field(description="Jak pilnie trzeba odpowiedzieć.")
    reply_draft: str = Field(
        max_length=2000,
        description="Szkic uprzejmej odpowiedzi do klienta, po polsku.",
    )


# Bezpieczny wynik, gdy AI zawiedzie (błąd sieci, zły JSON, złe wartości).
FALLBACK_ANALYSIS = InquiryAnalysis(category="inne", priority="sredni", reply_draft="")
