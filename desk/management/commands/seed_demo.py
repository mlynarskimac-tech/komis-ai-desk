"""
Komenda: python manage.py seed_demo

Wypełnia bazę ZMYŚLONYMI danymi demo: użytkownicy, auta premium, zapytania.
Można ją uruchamiać wielokrotnie: auta i użytkownicy są aktualizowani,
a zapytania dodawane tylko wtedy, gdy w bazie nie ma jeszcze żadnego.
"""

from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from desk.models import Inquiry, Vehicle

# Konta demo (hasła są też w README). Tylko do pracy lokalnej!
DEMO_USERS = [
    # (login, hasło, czy_admin)
    ("pracownik", "Pracownik123!", False),
    ("admin", "Admin123!", True),
]

# Zmyślone auta: (marka, model, rocznik, przebieg km, cena PLN, VIN, status)
DEMO_VEHICLES = [
    ("BMW", "X5 xDrive30d", 2021, 68_000, "289900", "WBACV81070LN12345", "dostepne"),
    ("Mercedes-Benz", "E 220d", 2020, 94_500, "164900", "W1K2130041A987654", "dostepne"),
    ("Audi", "A6 Avant 45 TFSI", 2022, 41_200, "219000", "WAUZZZF29NN045678", "dostepne"),
    ("Porsche", "Macan S", 2019, 72_800, "259900", "WP1ZZZ95ZKLB34567", "zarezerwowane"),
    ("Volvo", "XC90 B5 AWD", 2021, 83_100, "234500", "YV1LFA2V6M1678901", "dostepne"),
    ("Lexus", "RX 450h", 2020, 59_900, "199900", "JTJHGKFA602034567", "dostepne"),
    ("BMW", "M340i xDrive", 2022, 28_400, "274900", "WBA5U71000FK23456", "sprzedane"),
    (
        "Land Rover",
        "Range Rover Velar D300",
        2020,
        77_300,
        "239000",
        "SALYA2BX5LA287654",
        "dostepne",
    ),
]

# Zmyślone zapytania: (imię, kontakt, kanał, VIN auta lub None, treść)
DEMO_INQUIRIES = [
    (
        "Tomasz",
        "tomasz.k@example.com",
        "otomoto",
        "WBACV81070LN12345",
        "Dzień dobry, czy BMW X5 jest jeszcze dostępne? Jestem zainteresowany.",
    ),
    (
        "Anna",
        "+48 600 100 200",
        "telefon",
        "W1K2130041A987654",
        "Chciałabym umówić się na jazdę próbną Mercedesem E 220d w sobotę rano.",
    ),
    (
        "Krzysztof",
        "k.nowicki@example.com",
        "email",
        "WAUZZZF29NN045678",
        "Jaka jest ostateczna cena Audi A6? Czy jest możliwy rabat przy szybkiej decyzji?",
    ),
    (
        "Michael",
        "michael.b@example.de",
        "mobile_de",
        "WP1ZZZ95ZKLB34567",
        "Hallo, Porsche Macan: ist das Auto unfallfrei? Gibt es ein Serviceheft?",
    ),
    (
        "Ewa",
        "ewa.m@example.com",
        "formularz",
        "YV1LFA2V6M1678901",
        "Czy weźmiecie moje Audi Q5 z 2017 roku w rozliczeniu za Volvo XC90?",
    ),
    (
        "Paweł",
        "+48 501 222 333",
        "telefon",
        "JTJHGKFA602034567",
        "Interesuje mnie leasing na Lexusa RX dla firmy. Jaka byłaby rata przy 20% wpłaty?",
    ),
    (
        "Marek",
        "marek.w@example.com",
        "email",
        "WBACV81070LN12345",
        "Przyjadę jutro z gotówką po BMW X5, proszę go dla mnie zatrzymać!",
    ),
    (
        "Joanna",
        "joanna.z@example.com",
        "email",
        "WBA5U71000FK23456",
        "Kupiłam u Was M340i dwa tygodnie temu i świeci się kontrolka silnika. Składam reklamację.",
    ),
    (
        "Robert",
        "+48 698 444 555",
        "otomoto",
        "SALYA2BX5LA287654",
        "Czy Velar ma pełną historię serwisową w ASO i czy przebieg jest potwierdzony?",
    ),
    (
        "Katarzyna",
        "kasia.p@example.com",
        "formularz",
        None,
        "Szukam kombi premium do 180 tys. zł, najlepiej diesel. Czy macie coś takiego?",
    ),
    (
        "Stefan",
        "stefan.h@example.de",
        "mobile_de",
        "W1K2130041A987654",
        "Ist der Mercedes E 220d noch verfügbar? Export nach Deutschland möglich?",
    ),
    (
        "Grzegorz",
        "g.lis@example.com",
        "formularz",
        None,
        "W jakich godzinach jest otwarty komis w weekend?",
    ),
]


class Command(BaseCommand):
    help = "Wypełnia bazę zmyślonymi danymi demo (użytkownicy, auta, zapytania)."

    @transaction.atomic
    def handle(self, *args, **options):
        self._create_users()
        vehicles_by_vin = self._create_vehicles()
        self._create_inquiries(vehicles_by_vin)
        self.stdout.write(self.style.SUCCESS("Dane demo gotowe."))

    def _create_users(self) -> None:
        for username, password, is_admin in DEMO_USERS:
            user, _ = User.objects.get_or_create(username=username)
            user.set_password(password)
            user.is_staff = is_admin  # admin ma dostęp do /admin/ i może usuwać
            user.is_superuser = is_admin
            user.save()
        self.stdout.write(f"Użytkownicy: {len(DEMO_USERS)}")

    def _create_vehicles(self) -> dict[str, Vehicle]:
        vehicles = {}
        for make, model, year, mileage, price, vin, status in DEMO_VEHICLES:
            vehicle = Vehicle.objects.filter(vin=vin).first() or Vehicle(vin=vin)
            vehicle.make = make
            vehicle.model = model
            vehicle.year = year
            vehicle.mileage_km = mileage
            vehicle.price_pln = Decimal(price)
            vehicle.status = status
            vehicle.full_clean()  # sprawdza walidację (m.in. VIN) przed zapisem
            vehicle.save()
            vehicles[vin] = vehicle
        self.stdout.write(f"Samochody: {len(vehicles)}")
        return vehicles

    def _create_inquiries(self, vehicles_by_vin: dict[str, Vehicle]) -> None:
        if Inquiry.objects.exists():
            self.stdout.write("Zapytania już istnieją, pomijam.")
            return
        for name, contact, channel, vin, content in DEMO_INQUIRIES:
            Inquiry.objects.create(
                customer_name=name,
                contact=contact,
                channel=channel,
                vehicle=vehicles_by_vin.get(vin) if vin else None,
                content=content,
            )
        self.stdout.write(f"Zapytania: {len(DEMO_INQUIRIES)}")
