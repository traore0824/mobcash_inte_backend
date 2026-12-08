"""
Page admin « WhatsApp » : état de la ligne Evolution, QR de connexion, déconnexion.
Activée par WHATSAPP_OTP_ENABLED=true (.env).
GET  /mobcash/whatsapp-line          → état ({"configured": false} si désactivé)
POST /mobcash/whatsapp-line/connect  → QR
POST /mobcash/whatsapp-line/logout   → déconnexion
"""

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .evolution_service import evolution_connect, evolution_logout, evolution_status


class WhatsAppLineStatusView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        return Response(evolution_status())


class WhatsAppLineConnectView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        result = evolution_connect()
        if not result.get("success"):
            return Response(result, status=status.HTTP_502_BAD_GATEWAY)
        return Response(result)


class WhatsAppLineLogoutView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        result = evolution_logout()
        if not result.get("success"):
            return Response(result, status=status.HTTP_502_BAD_GATEWAY)
        return Response({"success": True})
