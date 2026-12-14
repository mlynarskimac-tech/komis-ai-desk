"""Testy logiki modeli: walidacja VIN i komenda seed_demo."""

from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command

from desk.models import Inquiry, Vehicle


def make_vehicle(vin: str) -> Vehicle:
    return Vehicle(
        make="Audi",
        model="A6",
        year=2022,
        mileage_km=40_000,
        price_pln=Decimal("219000"),
        vin=vin,
    )


@pytest.mark.django_db
def test_valid_vin_passes_validation():
    make_vehicle("WAUZZZF29NN045678").full_clean()  # nie rzuca wyjątku


@pytest.mark.django_db
@pytest.mark.parametrize(
    "bad_vin",
    [
        "WAUZZZF29NN04567",  # 16 znaków
        "WAUZZZF29NN0456789",  # 18 znaków
        "WAUZZZF29NN04567O",  # litera O jest niedozwolona
        "wauzzzf29nn045678",  # małe litery
        "WAUZZZ-29NN045678",  # znak specjalny
    ],
)
def test_invalid_vin_is_rejected(bad_vin):
    with pytest.raises(ValidationError) as error:
        make_vehicle(bad_vin).full_clean()
    assert "vin" in error.value.message_dict


@pytest.mark.django_db
def test_seed_demo_creates_data_and_can_run_twice():
    call_command("seed_demo")
    call_command("seed_demo")  # drugi raz nie dubluje danych

    assert Vehicle.objects.count() == 8
    assert Inquiry.objects.count() == 12
    assert User.objects.get(username="admin").is_staff
    assert not User.objects.get(username="pracownik").is_staff
