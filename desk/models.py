"""
Modele bazy danych: samochód w komisie (Vehicle) i zapytanie klienta (Inquiry).

Relacja: jedno auto może mieć wiele zapytań (Inquiry.vehicle to ForeignKey).
Zapytanie nie musi dotyczyć konkretnego auta (np. "czy macie coś do 100 tys.?").
"""

from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

# VIN ma dokładnie 17 znaków: cyfry i wielkie litery, BEZ liter I, O, Q
# (w numerach VIN nie używa się ich, bo mylą się z cyframi 1 i 0).
vin_validator = RegexValidator(
    regex=r"^[A-HJ-NPR-Z0-9]{17}$",
    message="VIN musi mieć dokładnie 17 znaków: cyfry i wielkie litery bez I, O, Q.",
)


class Vehicle(models.Model):
    """Samochód wystawiony w komisie."""

    class Status(models.TextChoices):
        DOSTEPNE = "dostepne", "Dostępne"
        ZAREZERWOWANE = "zarezerwowane", "Zarezerwowane"
        SPRZEDANE = "sprzedane", "Sprzedane"

    make = models.CharField("marka", max_length=50)
    model = models.CharField("model", max_length=100)
    year = models.PositiveIntegerField("rocznik", validators=[MinValueValidator(1950)])
    mileage_km = models.PositiveIntegerField("przebieg (km)")
    price_pln = models.DecimalField("cena (PLN)", max_digits=10, decimal_places=2)
    vin = models.CharField("VIN", max_length=17, unique=True, validators=[vin_validator])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DOSTEPNE)

    class Meta:
        verbose_name = "samochód"
        verbose_name_plural = "samochody"
        ordering = ["make", "model"]

    def __str__(self) -> str:
        return f"{self.make} {self.model} ({self.year})"


class Inquiry(models.Model):
    """Zapytanie klienta, które trafiło do komisu dowolnym kanałem."""

    class Channel(models.TextChoices):
        FORMULARZ = "formularz", "Formularz na stronie"
        EMAIL = "email", "E-mail"
        MOBILE_DE = "mobile_de", "mobile.de"
        OTOMOTO = "otomoto", "Otomoto"
        TELEFON = "telefon", "Telefon"

    class Category(models.TextChoices):
        DOSTEPNOSC = "dostepnosc", "Dostępność"
        JAZDA_PROBNA = "jazda_probna", "Jazda próbna"
        CENA_NEGOCJACJE = "cena_negocjacje", "Cena / negocjacje"
        ROZLICZENIE_ZAMIANA = "rozliczenie_zamiana", "Auto w rozliczeniu / zamiana"
        FINANSOWANIE = "finansowanie", "Finansowanie"
        DOKUMENTY_HISTORIA = "dokumenty_historia", "Dokumenty / historia"
        REKLAMACJA = "reklamacja", "Reklamacja"
        INNE = "inne", "Inne"

    class Priority(models.TextChoices):
        NISKI = "niski", "Niski"
        SREDNI = "sredni", "Średni"
        WYSOKI = "wysoki", "Wysoki"

    class Status(models.TextChoices):
        NOWE = "nowe", "Nowe"
        W_TOKU = "w_toku", "W toku"
        ZAMKNIETE = "zamkniete", "Zamknięte"

    customer_name = models.CharField("imię klienta", max_length=100)
    contact = models.CharField("kontakt (e-mail lub telefon)", max_length=150)
    channel = models.CharField("kanał", max_length=20, choices=Channel.choices)
    content = models.TextField("treść zapytania")
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,  # usunięcie auta nie kasuje historii zapytań
        null=True,
        blank=True,
        related_name="inquiries",
        verbose_name="samochód",
    )

    # Pola wypełniane przez AI (pracownik może je potem poprawić).
    # Puste ("") = zapytanie jeszcze nie było analizowane.
    category = models.CharField(
        "kategoria", max_length=30, choices=Category.choices, blank=True, default=""
    )
    priority = models.CharField(
        "priorytet", max_length=10, choices=Priority.choices, blank=True, default=""
    )
    ai_reply_draft = models.TextField("szkic odpowiedzi AI", blank=True, default="")

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOWE)
    created_at = models.DateTimeField("utworzono", auto_now_add=True)
    updated_at = models.DateTimeField("zmieniono", auto_now=True)

    class Meta:
        verbose_name = "zapytanie"
        verbose_name_plural = "zapytania"
        ordering = ["-created_at"]  # najnowsze na górze

    def __str__(self) -> str:
        return f"#{self.pk} {self.customer_name}: {self.content[:40]}"
