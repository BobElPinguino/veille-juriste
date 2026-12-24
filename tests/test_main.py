import json
from dataclasses import replace

import pytest
import requests

from src import main, telegram
from src.modele import Offre


def offre(numero, intitule="Juriste H/F"):
    return Offre(str(numero), "S", intitule, "Org", "Lyon", "CDI", f"https://x.fr/{numero}")


class Source:
    """Fausse source ; fiche : description complète, ou exception à lever."""

    def __init__(self, nom, *offres, fiche="Droit public.", panne=False):
        self.NOM, self.offres, self.fiche, self.panne = nom, offres, fiche, panne
        self.fiches_lues = []

    def collecter(self):
        if self.panne:
            raise RuntimeError("source en panne")
        return list(self.offres)

    def completer(self, offre):
        self.fiches_lues.append(offre.id)
        if isinstance(self.fiche, Exception):
            raise self.fiche
        return replace(offre, description=self.fiche)


@pytest.fixture
def veille(monkeypatch, tmp_path):
    class Veille:
        chemin = tmp_path / "data" / "vues.json"
        messages = []

        def passer(self, *sources, envoyer=None):
            self.messages = []
            monkeypatch.setattr(main, "SOURCES", sources)
            monkeypatch.setattr(telegram, "envoyer", envoyer or self.messages.append)
            return main.veiller(self.chemin)

    return Veille()


def test_premier_passage_silencieux_puis_nouvelle_offre(veille):
    premiere = Source("A", offre(1))
    assert veille.passer(premiere) == 0
    assert veille.messages == [] and premiere.fiches_lues == []
    deuxieme = Source("A", offre(1), offre(2))
    veille.passer(deuxieme)
    assert len(veille.messages) == 1 and "https://x.fr/2" in veille.messages[0]
    assert deuxieme.fiches_lues == ["2"]
    veille.passer(Source("A", offre(1), offre(2)))
    assert veille.messages == []


def test_offre_rejetee_n_est_ni_envoyee_ni_relue(veille):
    veille.passer(Source("A"))
    veille.passer(Source("A", offre(1), fiche="Droit des sociétés."))
    assert veille.messages == []
    source = Source("A", offre(1), fiche="Droit des sociétés.")
    veille.passer(source)
    assert source.fiches_lues == []


def test_fiche_non_lue_si_le_poste_n_est_pas_juriste(veille):
    veille.passer(Source("A"))
    source = Source("A", offre(1, "Avocat droit public"))
    veille.passer(source)
    assert source.fiches_lues == [] and veille.messages == []


def test_meme_offre_sur_deux_sources_envoyee_une_fois(veille):
    veille.passer(Source("A"), Source("B"))
    veille.passer(Source("A", offre(1)), Source("B", offre(1)))
    assert len(veille.messages) == 1


def test_source_ajoutee_plus_tard_est_silencieuse_au_premier_passage(veille):
    veille.passer(Source("A"))
    veille.passer(Source("A", offre(1)), Source("B", offre(2)))
    assert len(veille.messages) == 1 and "https://x.fr/1" in veille.messages[0]


def test_source_en_panne_ne_bloque_pas_les_autres(veille):
    veille.passer(Source("B"))
    assert veille.passer(Source("A", panne=True), Source("B", offre(1))) == 0
    assert len(veille.messages) == 1
    assert json.loads(veille.chemin.read_text("utf-8"))["sources_initialisees"] == ["B"]


def test_toutes_les_sources_en_panne(veille):
    assert veille.passer(Source("A", panne=True)) == 1


def test_fiche_en_panne_est_retentee(veille):
    veille.passer(Source("A"))
    veille.passer(Source("A", offre(1), fiche=ValueError("fiche illisible")))
    assert veille.messages == []
    veille.passer(Source("A", offre(1)))
    assert len(veille.messages) == 1


def test_fiche_retiree_jugee_sur_le_flux(veille):
    reponse = requests.Response()
    reponse.status_code = 404
    veille.passer(Source("A"))
    absente = requests.HTTPError(response=reponse)
    veille.passer(Source("A", offre(1, "Juriste droit public"), offre(2), fiche=absente))
    assert len(veille.messages) == 1 and "https://x.fr/1" in veille.messages[0]


def test_envoi_rate_est_retente(veille):
    def echec(_):
        raise telegram.ErreurTelegram("HTTP 500")

    veille.passer(Source("A"))
    assert veille.passer(Source("A", offre(1)), envoyer=echec) == 1
    veille.passer(Source("A", offre(1)))
    assert len(veille.messages) == 1


def test_fichier_corrompu_leve_une_erreur(veille):
    veille.chemin.parent.mkdir()
    veille.chemin.write_text("{", "utf-8")
    with pytest.raises(json.JSONDecodeError):
        veille.passer(Source("A", offre(1)))
