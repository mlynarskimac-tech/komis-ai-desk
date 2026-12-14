"""Panel administracyjny Django (/admin/) dla aut i zapytań."""

from django.contrib import admin

from .models import Inquiry, Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("__str__", "vin", "mileage_km", "price_pln", "status")
    list_filter = ("status", "make")
    search_fields = ("make", "model", "vin")


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer_name",
        "channel",
        "category",
        "priority",
        "status",
        "created_at",
    )
    list_filter = ("status", "category", "priority", "channel")
    search_fields = ("customer_name", "contact", "content")
