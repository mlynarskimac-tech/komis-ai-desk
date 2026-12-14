"""
Widoki API (ViewSety). Router w desk/urls.py tworzy z nich adresy CRUD:

    GET/POST         /api/vehicles/            lista / dodanie auta
    GET/PUT/PATCH/DELETE /api/vehicles/{id}/   szczegóły / edycja / usunięcie
    (tak samo dla /api/inquiries/)
    POST             /api/inquiries/{id}/analyze/   analiza zapytania przez AI
"""

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .ai.service import analyze_inquiry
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

    @action(detail=True, methods=["post"])
    def analyze(self, request, pk=None):
        """AI ustala kategorię, priorytet i szkic odpowiedzi, a my zapisujemy wynik."""
        inquiry = self.get_object()  # 404, jeśli zapytanie nie istnieje

        # analyze_inquiry NIGDY nie rzuca wyjątku: przy błędzie AI zwraca fallback.
        result, used_fallback = analyze_inquiry(inquiry)

        inquiry.category = result.category
        inquiry.priority = result.priority
        inquiry.ai_reply_draft = result.reply_draft
        inquiry.save(update_fields=["category", "priority", "ai_reply_draft", "updated_at"])

        data = self.get_serializer(inquiry).data
        data["ai_fallback"] = used_fallback  # True = AI zawiodło, użyto wartości domyślnych
        return Response(data)
