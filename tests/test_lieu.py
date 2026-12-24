import pytest

from src.lieu import lieu_accepte
from src.sources.emploi_territorial import avec_departement


@pytest.mark.parametrize(
    "ville",
    [
        "Paris",
        "PARIS 7EME",
        "75014",
        "LA DEFENSE",
        "St Ouen",
        "Plateau de Saclay",
        "Seine Saint-Denis (93), France",
        "Paris 75020 ( Ile de France )",
        "Provins (77)",
        "1, rue Cabanis  75674  Paris cedex 14",
        "BORDEAUX",
        "Mérignac",
        "33700 MERIGNAC",
        "Villeurbanne (69)",
        "Labège (31)",
        "2 rue roger camboulives 31000 Toulouse",
        "SAINT-ANDRE-LEZ-LILLE (59350)",
        "Villeneuve-d'Ascq (59)",
        "Le Havre",
        "33600 Pessac",
        "Roubaix (59)",
        "Tourcoing",
        "Harfleur (76)",
    ],
)
def test_lieu_accepte(ville):
    assert lieu_accepte(ville)


@pytest.mark.parametrize(
    "ville",
    [
        "Marseille",
        "Schiltigheim, France, 67300",
        "81 route de pessan BP 20569, Auch (32)",
        "3 contour de la motte, 35044 Rennes cédex",
        "Rouen (76)",  # même département que Le Havre, mais à 70 km
        "Jeumont",
        "Dunkerque (59)",
        "Arcachon (33)",
        "Saint-Denis (974)",  # homonyme à La Réunion
        "8 rue de Paris 35000 Rennes",
        "Ille et Vilaine (35), France",
        "CAYENNE CEDEX (973)",
        "Rhône (69), France",
        "Non précisée",
        "Genay (69)",  # à plus de 10 km de Lyon
        "Gradignan (33)",  # à plus de 10 km de Bordeaux
    ],
)
def test_lieu_refuse(ville):
    assert not lieu_accepte(ville)


@pytest.mark.parametrize(
    "ville, reference, attendu",
    [
        ("Genay", "O069261222001095", "Genay (69)"),
        ("Mamoudzou", "O976261222001095", "Mamoudzou (976)"),
        ("31000 Toulouse", "O031261222001095", "31000 Toulouse"),
        ("Paris", "MEF_2026-33655", "Paris"),
        ("Non précisée", "O069261222001095", "Non précisée"),
    ],
)
def test_departement_deduit_de_la_reference(ville, reference, attendu):
    assert avec_departement(ville, reference) == attendu
