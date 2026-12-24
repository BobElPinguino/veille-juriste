import pytest
import requests

from src import telegram
from src.modele import Offre


class Reponse:
    def __init__(self, status_code, contenu=None):
        self.status_code = status_code
        self.ok = status_code == 200
        self.contenu = contenu or {}

    def json(self):
        return self.contenu


@pytest.fixture(autouse=True)
def cles(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "jeton-factice")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")


def test_format():
    offre = Offre("1", "Emploi-Territorial", "Juriste <A&B>", "Org", "Lyon", "CDI", "https://x.fr/?a=1&b=2")
    assert telegram.formater(offre, ("Droit public général",)).split("\n") == [
        "<b>Emploi-Territorial : Juriste &lt;A&amp;B&gt;</b>",
        "Org",
        "Lyon | CDI",
        "Domaine : Droit public général",
        "https://x.fr/?a=1&amp;b=2",
    ]


def test_limite_de_debit_puis_succes(monkeypatch):
    reponses = [Reponse(429, {"parameters": {"retry_after": 7}}), Reponse(200)]
    pauses = []
    monkeypatch.setattr(telegram.requests, "post", lambda *a, **k: reponses.pop(0))
    monkeypatch.setattr(telegram.time, "sleep", pauses.append)
    telegram.envoyer("bonjour")
    assert pauses == [7]


def test_erreur_http(monkeypatch):
    reponse = Reponse(400, {"description": "chat not found"})
    monkeypatch.setattr(telegram.requests, "post", lambda *a, **k: reponse)
    with pytest.raises(telegram.ErreurTelegram, match="chat not found"):
        telegram.envoyer("bonjour")


def test_le_jeton_ne_fuit_pas_dans_les_erreurs(monkeypatch):
    def post(url, **_):
        raise requests.ConnectionError(url)

    monkeypatch.setattr(telegram.requests, "post", post)
    with pytest.raises(telegram.ErreurTelegram) as erreur:
        telegram.envoyer("bonjour")
    assert "jeton-factice" not in str(erreur.value)
    assert erreur.value.__suppress_context__
