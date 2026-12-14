"""
Testy części AI. Żaden test nie łączy się z prawdziwym modelem:
- FakeLLM działa lokalnie,
- AnthropicLLM dostaje wstrzykniętego "udawanego" klienta (MagicMock),
- endpoint z fallbackiem testujemy z podmienionym get_llm.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from desk.ai.llm import AnthropicLLM, FakeLLM, get_llm
from desk.ai.schemas import FALLBACK_ANALYSIS, InquiryAnalysis
from desk.ai.service import analyze_inquiry
from desk.models import Inquiry

# --- FakeLLM: logika słów kluczowych (bez bazy danych) -------------------------------


@pytest.mark.parametrize(
    ("content", "category", "priority"),
    [
        ("Czy auto jest jeszcze dostępne?", "dostepnosc", "sredni"),
        ("Przyjadę jutro z gotówką, proszę zatrzymać auto", "dostepnosc", "wysoki"),
        ("Chcę umówić jazdę próbną", "jazda_probna", "sredni"),
        ("Jaka jest ostateczna cena? Możliwy rabat?", "cena_negocjacje", "sredni"),
        ("Czy weźmiecie moje auto w rozliczeniu?", "rozliczenie_zamiana", "sredni"),
        ("Jaka rata leasingu dla firmy?", "finansowanie", "sredni"),
        ("Czy jest historia serwisowa?", "dokumenty_historia", "sredni"),
        ("Ist das Auto unfallfrei?", "dokumenty_historia", "sredni"),
        ("Składam reklamację, świeci kontrolka", "reklamacja", "wysoki"),
        ("W jakich godzinach jesteście otwarci?", "inne", "niski"),
    ],
)
def test_fake_llm_guesses_category_and_priority(content, category, priority):
    inquiry = Inquiry(customer_name="Jan", contact="x", channel="email", content=content)

    result = FakeLLM().analyze(inquiry)

    assert result["category"] == category
    assert result["priority"] == priority
    assert result["reply_draft"].startswith("Dzień dobry")


def test_fake_llm_draft_mentions_sold_car(vehicle):
    vehicle.status = "sprzedane"
    inquiry = Inquiry(customer_name="Jan", contact="x", channel="email", content="Dostępne?")
    inquiry.vehicle = vehicle

    draft = FakeLLM().analyze(inquiry)["reply_draft"]

    assert "BMW X5" in draft
    assert "sprzedany" in draft


def test_get_llm_without_key_returns_fake(settings):
    settings.ANTHROPIC_API_KEY = ""
    assert isinstance(get_llm(), FakeLLM)


def test_get_llm_with_key_returns_anthropic(settings):
    settings.ANTHROPIC_API_KEY = "sk-test-nieprawdziwy"
    assert isinstance(get_llm(), AnthropicLLM)  # sam obiekt, bez wywołania sieci


# --- AnthropicLLM z udawanym klientem SDK ------------------------------------------------


def make_fake_sdk(parsed_output, stop_reason="end_turn") -> MagicMock:
    """Udaje anthropic.Anthropic(): messages.parse() zwraca obiekt jak prawdziwe SDK."""
    fake_sdk = MagicMock()
    fake_sdk.messages.parse.return_value = SimpleNamespace(
        parsed_output=parsed_output, stop_reason=stop_reason
    )
    return fake_sdk


def test_anthropic_llm_sends_pydantic_schema_and_returns_result(inquiry):
    expected = InquiryAnalysis(category="dostepnosc", priority="wysoki", reply_draft="Dzień dobry")
    fake_sdk = make_fake_sdk(expected)
    llm = AnthropicLLM(api_key="sk-test", model="claude-test", client=fake_sdk)

    result, used_fallback = analyze_inquiry(inquiry, llm=llm)

    assert result == expected
    assert used_fallback is False
    call_kwargs = fake_sdk.messages.parse.call_args.kwargs
    assert call_kwargs["output_format"] is InquiryAnalysis  # structured output
    assert call_kwargs["model"] == "claude-test"
    assert inquiry.content in call_kwargs["messages"][0]["content"]


def test_anthropic_llm_refusal_gives_fallback(inquiry):
    llm = AnthropicLLM(api_key="sk-test", model="m", client=make_fake_sdk(None, "refusal"))

    result, used_fallback = analyze_inquiry(inquiry, llm=llm)

    assert result == FALLBACK_ANALYSIS
    assert used_fallback is True


# --- Serwis: fallback przy błędach -------------------------------------------------------


class BrokenLLM:
    """Model, który zawsze rzuca wyjątek (np. brak internetu)."""

    def analyze(self, inquiry):
        raise TimeoutError("model nie odpowiedział")


class BadDataLLM:
    """Model, który zwraca dane spoza schematu."""

    def analyze(self, inquiry):
        return {"category": "pilne_bardzo", "priority": "ekstra", "reply_draft": "?"}


@pytest.mark.parametrize("llm", [BrokenLLM(), BadDataLLM()])
def test_service_returns_fallback_on_error(inquiry, llm):
    result, used_fallback = analyze_inquiry(inquiry, llm=llm)

    assert used_fallback is True
    assert result.category == "inne"
    assert result.priority == "sredni"
    assert result.reply_draft == ""


# --- Endpoint POST /api/inquiries/{id}/analyze/ ---------------------------------------


def test_analyze_endpoint_with_fake_llm_saves_result(employee_client, inquiry):
    response = employee_client.post(f"/api/inquiries/{inquiry.id}/analyze/")

    assert response.status_code == 200
    data = response.json()
    assert data["category"] == "dostepnosc"
    assert data["priority"] == "wysoki"  # "jutro z gotówką"
    assert "BMW X5" in data["ai_reply_draft"]
    assert data["ai_fallback"] is False

    inquiry.refresh_from_db()  # wynik zapisany w bazie
    assert inquiry.category == "dostepnosc"
    assert inquiry.priority == "wysoki"


@pytest.mark.parametrize("llm", [BrokenLLM(), BadDataLLM()])
def test_analyze_endpoint_fallback_does_not_crash(employee_client, inquiry, llm):
    with patch("desk.ai.service.get_llm", return_value=llm):
        response = employee_client.post(f"/api/inquiries/{inquiry.id}/analyze/")

    assert response.status_code == 200
    data = response.json()
    assert data["ai_fallback"] is True
    assert data["category"] == "inne"
    assert data["priority"] == "sredni"
    assert data["ai_reply_draft"] == ""


@pytest.mark.django_db
def test_analyze_requires_login(api_client, inquiry):
    assert api_client.post(f"/api/inquiries/{inquiry.id}/analyze/").status_code == 401


@pytest.mark.django_db
def test_analyze_missing_inquiry_returns_404(employee_client):
    assert employee_client.post("/api/inquiries/9999/analyze/").status_code == 404
