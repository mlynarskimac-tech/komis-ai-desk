"""
Uprawnienia API.

Zasada w komisie:
- każdy zalogowany pracownik może przeglądać, dodawać i edytować auta i zapytania,
- USUWAĆ może tylko administrator (użytkownik z is_staff=True).
"""

from rest_framework.permissions import BasePermission


class OnlyAdminCanDelete(BasePermission):
    message = "Usuwać może tylko administrator."

    def has_permission(self, request, view) -> bool:
        if request.method == "DELETE":
            return bool(request.user and request.user.is_staff)
        return True
