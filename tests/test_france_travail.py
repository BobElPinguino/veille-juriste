import pytest

from src.filtre import filtrer
from src.sources import france_travail

BRUT = {
    "id": "123ABC",
    "intitule": "Juriste droit public (H/F)",
    "description": "Conseil aux services.",
    "lieuTravail": {"libelle": "69 - Lyon"},
    "entreprise": {"nom": "Métropole"},
    "typeContrat": "CDI",
    "typeContratLibelle": "CDI",
    "natureContrat": "Contrat travail",
    "alternance": False,
    "origineOffre": {"urlOrigine": "https://exemple.fr/123ABC"},
}


class Reponse:
    def __init__(self, contenu, status_code=200):
        self.contenu = contenu
        self.status_code = status_code

    def raise_for_status(self):
        pass

    def json(self):
        return self.contenu


@pytest.fixture
def api(monkeypatch):
    """Simule l'API : renvoie les pages dans l'ordre et garde les plages demandées."""

    def installer(*reponses):
        file, plages = list(reponses), []

        def get(url, params, headers, timeout):
            assert headers["Authorization"] == "Bearer jeton"
            plages.append(params["range"])
            return file.pop(0)

        monkeypatch.setattr(france_travail, "_jeton", lambda: "jeton")
        monkeypatch.setattr(france_travail.requests, "get", get)
        return plages

    return installer


def test_conversion():
    offre = france_travail._convertir(BRUT)
    assert offre.id == "france-travail:123ABC"
    assert (offre.organisme, offre.ville, offre.type_contrat) == ("Métropole", "69 - Lyon", "CDI")
    assert offre.lien == "https://exemple.fr/123ABC"


def test_conversion_champs_absents():
    offre = france_travail._convertir({"id": "1", "intitule": "Juriste"})
    assert offre.organisme == "Non précisé"
    assert offre.lien.endswith("/detail/1")


@pytest.mark.parametrize(
    "champs", [{"alternance": True}, {"natureContrat": "Contrat apprentissage"}]
)
def test_alternance_signalee_par_l_api_est_rejetee(champs):
    assert filtrer(france_travail._convertir(BRUT)).accepte
    assert not filtrer(france_travail._convertir({**BRUT, **champs})).accepte


def test_pagination(api):
    plages = api(Reponse({"resultats": [BRUT] * 150}, 206), Reponse({"resultats": [BRUT] * 10}, 206))
    assert len(france_travail.collecter()) == 160
    assert plages == ["0-149", "150-299"]


def test_aucun_resultat(api):
    api(Reponse(None, 204))
    assert france_travail.collecter() == []
