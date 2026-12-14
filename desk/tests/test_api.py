"""Testy API: logowanie JWT, uprawnienia, CRUD i filtrowanie."""

import pytest

from desk.models import Inquiry, Vehicle

from .conftest import PASSWORD

# --- Logowanie i uprawnienia -------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/api/vehicles/", "/api/inquiries/"])
def test_without_token_returns_401(api_client, url):
    assert api_client.get(url).status_code == 401


@pytest.mark.django_db
def test_jwt_login_and_use_token(api_client, employee):
    response = api_client.post(
        "/api/token/", {"username": "pracownik", "password": PASSWORD}, format="json"
    )
    assert response.status_code == 200
    access = response.json()["access"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    assert api_client.get("/api/inquiries/").status_code == 200


@pytest.mark.django_db
def test_wrong_password_returns_401(api_client, employee):
    response = api_client.post(
        "/api/token/", {"username": "pracownik", "password": "zle-haslo"}, format="json"
    )
    assert response.status_code == 401


def test_employee_cannot_delete_vehicle(employee_client, vehicle):
    response = employee_client.delete(f"/api/vehicles/{vehicle.id}/")
    assert response.status_code == 403
    assert Vehicle.objects.filter(id=vehicle.id).exists()


def test_admin_can_delete_vehicle(admin_client, vehicle):
    response = admin_client.delete(f"/api/vehicles/{vehicle.id}/")
    assert response.status_code == 204
    assert not Vehicle.objects.filter(id=vehicle.id).exists()


# --- CRUD: auta ----------------------------------------------------------------------


@pytest.mark.django_db
def test_create_vehicle_normalizes_vin(employee_client):
    payload = {
        "make": "Volvo",
        "model": "XC90",
        "year": 2021,
        "mileage_km": 83_100,
        "price_pln": "234500.00",
        "vin": " yv1lfa2v6m1678901 ",  # małe litery i spacje
    }
    response = employee_client.post("/api/vehicles/", payload, format="json")

    assert response.status_code == 201
    assert response.json()["vin"] == "YV1LFA2V6M1678901"
    assert response.json()["status"] == "dostepne"


@pytest.mark.django_db
def test_create_vehicle_with_bad_vin_returns_400(employee_client):
    payload = {
        "make": "Volvo",
        "model": "XC90",
        "year": 2021,
        "mileage_km": 1000,
        "price_pln": "1000.00",
        "vin": "ZA-KROTKI",
    }
    response = employee_client.post("/api/vehicles/", payload, format="json")

    assert response.status_code == 400
    assert "vin" in response.json()


def test_update_vehicle_status(employee_client, vehicle):
    response = employee_client.patch(
        f"/api/vehicles/{vehicle.id}/", {"status": "zarezerwowane"}, format="json"
    )
    assert response.status_code == 200
    vehicle.refresh_from_db()
    assert vehicle.status == "zarezerwowane"


# --- CRUD: zapytania -------------------------------------------------------------------


def test_inquiry_crud(employee_client, admin_client, vehicle):
    # CREATE
    payload = {
        "customer_name": "Anna",
        "contact": "+48 600 100 200",
        "channel": "telefon",
        "content": "Czy mogę umówić jazdę próbną?",
        "vehicle": vehicle.id,
    }
    response = employee_client.post("/api/inquiries/", payload, format="json")
    assert response.status_code == 201
    inquiry_id = response.json()["id"]
    assert response.json()["status"] == "nowe"
    assert response.json()["vehicle_name"] == "BMW X5 xDrive30d (2021)"

    # READ (lista i szczegóły)
    assert len(employee_client.get("/api/inquiries/").json()) == 1
    assert employee_client.get(f"/api/inquiries/{inquiry_id}/").status_code == 200

    # UPDATE: pracownik poprawia szkic i zmienia status
    response = employee_client.patch(
        f"/api/inquiries/{inquiry_id}/",
        {"status": "w_toku", "ai_reply_draft": "Zapraszamy w sobotę o 10:00."},
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["status"] == "w_toku"

    # DELETE (tylko admin)
    assert admin_client.delete(f"/api/inquiries/{inquiry_id}/").status_code == 204
    assert not Inquiry.objects.exists()


@pytest.mark.django_db
def test_create_inquiry_with_wrong_channel_returns_400(employee_client):
    payload = {
        "customer_name": "Jan",
        "contact": "jan@example.com",
        "channel": "golab_pocztowy",
        "content": "Pytanie",
    }
    response = employee_client.post("/api/inquiries/", payload, format="json")
    assert response.status_code == 400
    assert "channel" in response.json()


def test_filter_inquiries_by_status_category_priority(employee_client, inquiry):
    Inquiry.objects.create(
        customer_name="Ewa",
        contact="ewa@example.com",
        channel="formularz",
        content="Godziny otwarcia?",
        category="inne",
        priority="niski",
        status="zamkniete",
    )
    inquiry.category = "dostepnosc"
    inquiry.priority = "wysoki"
    inquiry.save()

    def ids(query: str) -> list[int]:
        return [item["id"] for item in employee_client.get(f"/api/inquiries/?{query}").json()]

    assert ids("priority=wysoki") == [inquiry.id]
    assert ids("category=dostepnosc&status=nowe") == [inquiry.id]
    assert len(ids("status=zamkniete")) == 1
    assert ids("priority=sredni") == []
