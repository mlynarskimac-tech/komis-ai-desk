"""Serializery: zamiana modeli na JSON i walidacja danych przychodzących do API."""

from rest_framework import serializers

from .models import Inquiry, Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = ["id", "make", "model", "year", "mileage_km", "price_pln", "vin", "status"]

    def to_internal_value(self, data):
        # Wygoda dla pracownika: VIN wpisany małymi literami lub ze spacjami
        # zamieniamy na wielkie litery bez spacji, ZANIM zadziała walidacja.
        if isinstance(data.get("vin"), str):
            data = data.copy()
            data["vin"] = data["vin"].strip().upper()
        return super().to_internal_value(data)


class InquirySerializer(serializers.ModelSerializer):
    # Czytelna nazwa auta w odpowiedzi, np. "BMW X5 xDrive30d (2021)".
    vehicle_name = serializers.StringRelatedField(source="vehicle", read_only=True)

    class Meta:
        model = Inquiry
        fields = [
            "id",
            "customer_name",
            "contact",
            "channel",
            "content",
            "vehicle",
            "vehicle_name",
            "category",
            "priority",
            "ai_reply_draft",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]
