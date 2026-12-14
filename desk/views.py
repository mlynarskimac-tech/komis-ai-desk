"""
Widoki API (ViewSety). Router w desk/urls.py tworzy z nich adresy CRUD:

    GET/POST         /api/vehicles/            lista / dodanie auta
    GET/PUT/PATCH/DELETE /api/vehicles/{id}/   szczegóły / edycja / usunięcie
    (tak samo dla /api/inquiries/)
"""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Inquiry, Vehicle
from .permissions import OnlyAdminCanDelete
from .serializers import InquirySerializer, VehicleSerializer


class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [IsAuthenticated, OnlyAdminCanDelete]
    filterset_fields = ["status", "make"]


class InquiryViewSet(viewsets.ModelViewSet):
    # select_related: auto pobieramy jednym zapytaniem SQL razem z zapytaniem klienta
    queryset = Inquiry.objects.select_related("vehicle")
    serializer_class = InquirySerializer
    permission_classes = [IsAuthenticated, OnlyAdminCanDelete]
    # Filtrowanie, np. /api/inquiries/?status=nowe&priority=wysoki
    filterset_fields = ["status", "category", "priority", "channel", "vehicle"]
