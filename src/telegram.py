"""Mise en forme et envoi des alertes Telegram."""

import os
import time
from html import escape

import requests

from src.modele import Offre

ESSAIS = 3
DELAI = 30


class ErreurTelegram(Exception):
    pass


def formater(offre: Offre, domaines: tuple[str, ...]) -> str:
    return "\n".join(
        [
            f"<b>{escape(offre.source)} : {escape(offre.intitule)}</b>",
            escape(offre.organisme),
            f"{escape(offre.ville)} | {escape(offre.type_contrat)}",
            f"Domaine : {escape(', '.join(domaines))}",
            escape(offre.lien),
        ]
    )


def envoyer(message: str) -> None:
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage"
    corps = {
        "chat_id": os.environ["TELEGRAM_CHAT_ID"],
        "text": message,
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": True},
    }
    for _ in range(ESSAIS):
        try:
            reponse = requests.post(url, json=corps, timeout=DELAI)
        except requests.RequestException as erreur:
            # L'exception d'origine contient l'URL, donc le jeton du bot.
            raise ErreurTelegram(f"réseau : {type(erreur).__name__}") from None
        if reponse.ok:
            return
        try:
            detail = reponse.json()
        except ValueError:
            detail = {}
        if reponse.status_code != 429:
            break
        time.sleep(detail.get("parameters", {}).get("retry_after", 5))
    raise ErreurTelegram(f"HTTP {reponse.status_code} : {detail.get('description', 'sans détail')}")
