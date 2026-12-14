"""
Serwis AI: jedno miejsce, które łączy model, walidację Pydantic i fallback.

Zasada: "waliduj, nie ufaj". Cokolwiek zwróci model (obiekt, słownik, śmieci),
przepuszczamy przez InquiryAnalysis. Każdy błąd kończy się bezpiecznym
FALLBACK_ANALYSIS, więc endpoint /analyze/ nigdy się nie wywraca.
"""

import logging

from pydantic import ValidationError

from desk.models import Inquiry

from .llm import get_llm
from .schemas import FALLBACK_ANALYSIS, InquiryAnalysis

logger = logging.getLogger(__name__)


def analyze_inquiry(inquiry: Inquiry, llm=None) -> tuple[InquiryAnalysis, bool]:
    """
    Analizuje zapytanie i zwraca parę: (wynik, czy_użyto_fallbacku).

    `llm` można podać z zewnątrz (np. w testach). Domyślnie get_llm() wybiera
    Claude (gdy jest klucz) albo atrapę FakeLLM.
    """
    llm = llm or get_llm()
    try:
        raw_result = llm.analyze(inquiry)
        # model_validate przyjmuje zarówno słownik, jak i gotowy obiekt.
        # Sprawdza m.in., czy kategoria i priorytet mają dozwolone wartości.
        result = InquiryAnalysis.model_validate(raw_result, from_attributes=True)
    except ValidationError as exc:
        logger.warning("AI zwróciło dane niezgodne ze schematem: %s", exc)
        return FALLBACK_ANALYSIS, True
    except Exception:  # błąd sieci, timeout, zły klucz API, odmowa modelu...
        logger.exception("Wywołanie AI nie powiodło się, używam fallbacku.")
        return FALLBACK_ANALYSIS, True
    return result, False
