"""Pluggable alert notification channels (Email SMTP + extensible Telegram/WhatsApp interfaces)."""
from abc import ABC, abstractmethod
from typing import Any, Dict


class NotificationChannel(ABC):
    channel_name: str

    @abstractmethod
    def status(self) -> Dict[str, Any]:
        raise NotImplementedError


class EmailSMTPChannel(NotificationChannel):
    channel_name = "EMAIL"

    def status(self) -> Dict[str, Any]:
        return {
            "channel": "EMAIL",
            "ready": True,
            "mode": "SMTP configurable por .env",
        }


class TelegramAuthorizedChannel(NotificationChannel):
    channel_name = "TELEGRAM"

    def status(self) -> Dict[str, Any]:
        return {
            "channel": "TELEGRAM",
            "ready": False,
            "mode": "Arquitectura preparada para Telegram Bot API autorizado",
        }


class WhatsAppAuthorizedChannel(NotificationChannel):
    channel_name = "WHATSAPP"

    def status(self) -> Dict[str, Any]:
        return {
            "channel": "WHATSAPP",
            "ready": False,
            "mode": "Arquitectura preparada para WhatsApp Business Cloud API autorizado",
        }


def get_notification_channels_status() -> list[Dict[str, Any]]:
    return [
        EmailSMTPChannel().status(),
        TelegramAuthorizedChannel().status(),
        WhatsAppAuthorizedChannel().status(),
    ]
