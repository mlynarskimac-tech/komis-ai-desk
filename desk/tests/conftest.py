"""Wspólne fixtures (dane testowe) dla wszystkich testów."""

from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from desk.models import Inquiry, Vehicle

PASSWORD = "Testowe-Haslo-123!"


@pytest.fixture(autouse=True)
def no_real_ai(settings):
    """Bezpiecznik: w testach NIGDY nie ma klucza API, więc nie wołamy prawdziwego modelu."""
    settings.ANTHROPIC_API_KEY = ""


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """Szybkie (niebezpieczne) hashowanie haseł, żeby testy działały szybciej."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def employee(db):
    return User.objects.create_user(username="pracownik", password=PASSWORD)


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(username="szef", password=PASSWORD)


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def employee_client(employee):
    client = APIClient()
    client.force_authenticate(user=employee)
    return client


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def vehicle(db):
    return Vehicle.objects.create(
        make="BMW",
        model="X5 xDrive30d",
        year=2021,
        mileage_km=68_000,
        price_pln=Decimal("289900.00"),
        vin="WBACV81070LN12345",
    )


@pytest.fixture
def inquiry(db, vehicle):
    return Inquiry.objects.create(
        customer_name="Marek",
        contact="marek@example.com",
        channel=Inquiry.Channel.EMAIL,
        content="Przyjadę jutro z gotówką po BMW X5, proszę go zatrzymać!",
        vehicle=vehicle,
    )
