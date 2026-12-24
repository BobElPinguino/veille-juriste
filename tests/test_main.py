import json

import pytest

from src import main, telegram
from src.modele import Offre


def offre(numero, intitule="Juriste droit public"):
    return Offre(str(numero), "S", intitule, "Org", "Lyon", "CDI", f"https://x.fr/{numero}")


@pytest.fixture
def veille(monkeypatch, tmp_path):
    """Lance un passage complet avec de fausses sources ; garde les messages envoyés."""

    class Veille:
        chemin = tmp_path / "data" / "vues.json"
        messages = []

        def passer(self, **sources):
            monkeypatch.setattr(main, "SOURCES", sources)
            self.messages = []
            monkeypatch.setattr(telegram, "envoyer", self.messages.append)
            return main.veiller(self.chemin)

    return Veille()


def panne():
    raise RuntimeError("source en panne")


def test_premier_passage_silencieux_puis_nouvelle_offre(veille):
    assert veille.passer(A=lambda: [offre(1)]) == 0
    assert veille.messages == []
    veille.passer(A=lambda: [offre(1), offre(2)])
    assert len(veille.messages) == 1 and "https://x.fr/2" in veille.messages[0]
    veille.passer(A=lambda: [offre(1), offre(2)])
    assert veille.messages == []


def test_offre_hors_domaine_jamais_envoyee(veille):
    veille.passer(A=lambda: [])
    veille.passer(A=lambda: [offre(1, "Juriste droit des affaires")])
    assert veille.messages == []


def test_source_ajoutee_plus_tard_est_silencieuse_au_premier_passage(veille):
    veille.passer(A=lambda: [])
    veille.passer(A=lambda: [offre(1)], B=lambda: [offre(2)])
    assert len(veille.messages) == 1 and "https://x.fr/1" in veille.messages[0]


def test_source_en_panne_ne_bloque_pas_les_autres(veille):
    veille.passer(B=lambda: [])
    assert veille.passer(A=panne, B=lambda: [offre(1)]) == 1
    assert len(veille.messages) == 1
    assert json.loads(veille.chemin.read_text("utf-8"))["sources_initialisees"] == ["B"]


def test_envoi_rate_est_retente(veille, monkeypatch):
    veille.passer(A=lambda: [])

    def echec(_):
        raise telegram.ErreurTelegram("HTTP 500")

    monkeypatch.setattr(main, "SOURCES", {"A": lambda: [offre(1)]})
    monkeypatch.setattr(telegram, "envoyer", echec)
    assert main.veiller(veille.chemin) == 1
    veille.passer(A=lambda: [offre(1)])
    assert len(veille.messages) == 1


def test_fichier_corrompu_leve_une_erreur(veille):
    veille.chemin.parent.mkdir()
    veille.chemin.write_text("{", "utf-8")
    with pytest.raises(json.JSONDecodeError):
        veille.passer(A=lambda: [offre(1)])
