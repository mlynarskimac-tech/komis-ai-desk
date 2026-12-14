"""Adresy API aplikacji desk. Router sam tworzy ścieżki CRUD dla ViewSetów."""

from rest_framework.routers import DefaultRouter

from .views import InquiryViewSet, VehicleViewSet

router = DefaultRouter()
router.register("vehicles", VehicleViewSet, basename="vehicle")
router.register("inquiries", InquiryViewSet, basename="inquiry")

urlpatterns = router.urls
