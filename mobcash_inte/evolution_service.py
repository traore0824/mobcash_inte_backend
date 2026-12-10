"""
Envoi WhatsApp direct via Evolution API (instance dédiée, ex. « fastxof »).

Configuration (.env) — désactivé par défaut, à activer marque par marque :
    WHATSAPP_OTP_ENABLED=true
    EVOLUTION_API_URL=https://api.trovebet.io:8443
    EVOLUTION_API_KEY=<clé de l'instance>
    EVOLUTION_INSTANCE=fastxof

Sans WHATSAPP_OTP_ENABLED=true (ou s'il manque une variable), rien ne change :
les codes OTP partent par SMS comme avant et la page admin « WhatsApp » est masquée.
"""

from __future__ import annotations

import logging
import os
import re

import requests

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = (10, 30)  # (connect, read)


def whatsapp_otp_flag() -> bool:
    return (os.getenv("WHATSAPP_OTP_ENABLED") or "").strip().lower() in ("1", "true", "yes", "on")


def _config() -> tuple[str, str, str] | None:
    if not whatsapp_otp_flag():
        return None
    url = (os.getenv("EVOLUTION_API_URL") or "").strip().rstrip("/")
    key = (os.getenv("EVOLUTION_API_KEY") or "").strip()
    instance = (os.getenv("EVOLUTION_INSTANCE") or "").strip()
    if not (url and key and instance):
        return None
    return url, key, instance


def is_evolution_configured() -> bool:
    return _config() is not None


def send_evolution_text(phone: str, text: str, typing_ms: int = 0) -> dict:
    """Envoie un texte WhatsApp. phone : avec indicatif pays (+ et espaces tolérés).

    typing_ms : Evolution affiche « en train d'écrire… » pendant ce délai avant d'envoyer.
    """
    cfg = _config()
    if not cfg:
        return {"success": False, "error": "evolution_not_configured"}
    url, key, instance = cfg

    number = re.sub(r"\D", "", phone or "")
    if not number:
        return {"success": False, "error": "invalid_phone"}
    if not text:
        return {"success": False, "error": "empty_message"}

    endpoint = f"{url}/message/sendText/{instance}"

    payload = {"text": text[:4096]}
    if typing_ms > 0:
        payload["delay"] = int(typing_ms)

    def _post(num):
        return requests.post(
            endpoint,
            headers={"apikey": key, "Content-Type": "application/json"},
            json={"number": num, **payload},
            timeout=REQUEST_TIMEOUT,
        )

    try:
        response = _post(number)
        # Bénin : les numéros passés à 10 chiffres (229 01 XXXXXXXX) sont souvent
        # encore enregistrés sur WhatsApp à l'ancien format 8 chiffres (229 XXXXXXXX).
        if (
            response.status_code == 400
            and number.startswith("22901")
            and len(number) == 13
            and '"exists":false' in (response.text or "").replace(" ", "")
        ):
            number = "229" + number[5:]
            response = _post(number)
    except Exception as e:
        logger.warning("Evolution send error to=%s: %s", number, e)
        return {"success": False, "error": str(e)}

    if response.status_code in (200, 201):
        try:
            data = response.json()
        except Exception:
            data = {}
        return {"success": True, "message_id": (data.get("key") or {}).get("id")}

    body = (response.text or "")[:500]
    error = "send_failed"
    if response.status_code == 400 and '"exists":false' in body.replace(" ", ""):
        error = "number_not_on_whatsapp"
    elif response.status_code == 401:
        error = "invalid_api_key"
    elif response.status_code == 404:
        error = "instance_not_found"
    logger.warning(
        "Evolution send failed to=%s status=%s body=%s", number, response.status_code, body
    )
    return {"success": False, "error": error, "status": response.status_code}


# --- Gestion de la connexion (page admin « WhatsApp ») ---

def _instance_call(method: str, path: str) -> dict:
    cfg = _config()
    if not cfg:
        return {"success": False, "error": "evolution_not_configured"}
    url, key, instance = cfg
    try:
        response = requests.request(
            method,
            f"{url}/instance/{path}/{instance}",
            headers={"apikey": key},
            timeout=REQUEST_TIMEOUT,
        )
        data = response.json() if response.content else {}
    except Exception as e:
        logger.warning("Evolution %s %s error: %s", method, path, e)
        return {"success": False, "error": str(e)}
    if response.status_code >= 400:
        return {"success": False, "error": "evolution_error", "status": response.status_code, "data": data}
    return {"success": True, "data": data}


def evolution_status() -> dict:
    """État de la ligne : open (connectée), connecting (QR en attente), close."""
    cfg = _config()
    if not cfg:
        return {"configured": False}
    res = _instance_call("GET", "connectionState")
    if not res.get("success"):
        return {"configured": True, "instance": cfg[2], "state": "unknown", "error": res.get("error")}
    state = ((res["data"] or {}).get("instance") or {}).get("state") or "unknown"
    return {"configured": True, "instance": cfg[2], "state": state}


def evolution_connect() -> dict:
    """Démarre la connexion et renvoie le QR (data URL base64) à scanner."""
    res = _instance_call("GET", "connect")
    if not res.get("success"):
        return res
    data = res["data"] or {}
    if data.get("base64"):
        return {"success": True, "qrcode": data["base64"], "pairing_code": data.get("pairingCode")}
    # Déjà connectée : pas de QR
    state = (data.get("instance") or {}).get("state")
    return {"success": True, "qrcode": None, "state": state}


def evolution_logout() -> dict:
    return _instance_call("DELETE", "logout")
