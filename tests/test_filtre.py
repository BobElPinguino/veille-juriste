from dataclasses import replace

import pytest

from src.filtre import (
    COMMANDE_PUBLIQUE,
    DROIT_PUBLIC,
    DROIT_PUBLIC_AFFAIRES,
    ENERGIE,
    FONCIER,
    est_poste_juriste,
    filtrer,
)
from src.modele import Offre


def offre(intitule, description="", organisme="Organisme", type_contrat="CDI"):
    return Offre(
        id="1",
        source="test",
        intitule=intitule,
        organisme=organisme,
        ville="Paris",
        type_contrat=type_contrat,
        lien="https://example.org/1",
        description=description,
    )


@pytest.mark.parametrize(
    "intitule, domaine",
    [
        ("Juriste droit public (H/F)", DROIT_PUBLIC),
        ("JURISTE EN DROIT ADMINISTRATIF", DROIT_PUBLIC),
        ("Juriste droit public des affaires", DROIT_PUBLIC_AFFAIRES),
        ("Juriste marchés publics", COMMANDE_PUBLIQUE),
        ("Juriste de la commande publique F/H", COMMANDE_PUBLIQUE),
        ("Juriste droit de l'énergie", ENERGIE),
        ("Juriste droit de l’énergie", ENERGIE),
        ("Juriste H/F énergies renouvelables", ENERGIE),
        ("Juriste confirmé(e) énergie", ENERGIE),
        ("Juriste droit de l'environnement et de l'énergie", ENERGIE),
    ],
)
def test_domaine_dans_intitule(intitule, domaine):
    resultat = filtrer(offre(intitule))
    assert resultat.accepte
    assert resultat.domaines == (domaine,)


@pytest.mark.parametrize(
    "description, domaine",
    [
        ("Vous conseillez les services en droit public.", DROIT_PUBLIC),
        ("Vous sécurisez les procédures de marchés publics.", COMMANDE_PUBLIQUE),
        ("Expertise en droit public des affaires exigée.", DROIT_PUBLIC_AFFAIRES),
        ("Bonne maîtrise du Code de l'énergie.", ENERGIE),
        ("Maîtrise du droit public, l'anglais est un plus.", DROIT_PUBLIC),
        ("Rédaction de contrats de droit public.", DROIT_PUBLIC),
    ],
)
def test_domaine_dans_description(description, domaine):
    resultat = filtrer(offre("Juriste H/F", description))
    assert resultat.accepte
    assert resultat.domaines == (domaine,)


@pytest.mark.parametrize(
    "intitule",
    [
        "Avocat droit public",
        "Avocat(e) / Juriste droit public",
        "Responsable marchés publics",
        "Assistant juridique droit public",
        "Stage - Juriste droit public",
        "Juriste droit public stagiaire",
        "Juriste commande publique en alternance",
        "Juriste droit public - Alternant(e)",
        "Apprenti juriste droit public",
    ],
)
def test_poste_refuse(intitule):
    assert not filtrer(offre(intitule)).accepte


@pytest.mark.parametrize("contrat", ["Stage", "Alternance", "Contrat d'apprentissage"])
def test_type_de_contrat_refuse(contrat):
    assert not filtrer(offre("Juriste droit public", type_contrat=contrat)).accepte


def test_alternance_annoncee_dans_la_description():
    assert not filtrer(offre("Juriste droit public", "Poste en alternance de 12 mois.")).accepte


def test_encadrer_un_stagiaire_reste_accepte():
    assert filtrer(offre("Juriste droit public", "Vous encadrez un stagiaire.")).accepte


def test_juriste_en_cabinet_d_avocats_reste_accepte():
    assert filtrer(offre("Juriste droit public - Cabinet d'avocats")).accepte


@pytest.mark.parametrize(
    "intitule",
    [
        "Juriste",
        "Juriste droit des affaires",
        "Juriste d'affaires",
        "Juriste droit privé",
        "Juriste droit des sociétés",
        "Juriste droit social",
        "Juriste propriété intellectuelle",
        "Juriste RGPD",
        "Juriste Informatique et libertés",
        "Juriste NTIC - Protection des données",
    ],
)
def test_domaine_exclu(intitule):
    assert not filtrer(offre(intitule)).accepte


def test_specialite_exclue_non_repechee_par_la_description():
    assert not filtrer(offre("Juriste droit des affaires", "Suivi de marchés publics.")).accepte


def test_intitule_mixte_accepte():
    resultat = filtrer(offre("Juriste droit des affaires et commande publique"))
    assert resultat.domaines == (COMMANDE_PUBLIQUE,)


@pytest.mark.parametrize(
    "intitule, organisme, description",
    [
        ("Juriste droit social", "EDF", "EDF, leader de l'énergie, recrute."),
        ("Juriste H/F", "TotalEnergies", "Acteur majeur du secteur de l'énergie."),
        ("Juriste Énergie Services", "Énergie Services", ""),
        ("Juriste droit social - Dalkia Énergie", "Dalkia", ""),
    ],
)
def test_employeur_ne_compte_pas_comme_domaine(intitule, organisme, description):
    assert not filtrer(offre(intitule, description, organisme)).accepte


@pytest.mark.parametrize(
    "description",
    [
        "Agent contractuel de droit public.",
        "Contrat à durée déterminée de droit public de 3 ans.",
        "Personne morale de droit public.",
        "Bac+5 en droit public ou privé.",
        "Master en droit privé ou en droit public.",
        "Des notions de commande publique seraient un plus.",
        "Une connaissance du droit public serait appréciée.",
        "Vous connaissez le droit\nPublic visé : entreprises.",
    ],
)
def test_faux_positifs_de_la_description(description):
    assert not filtrer(offre("Juriste H/F", description)).accepte


@pytest.mark.parametrize(
    "intitule, organisme, description",
    [
        ("Juriste foncier", "Métropole de Lyon", ""),
        ("Juriste foncier", "Établissement public foncier de Normandie", ""),
        ("Juriste foncier", "SNCF Réseau", "Procédures d'expropriation."),
        ("Juriste", "RTE", "Droit foncier et déclarations d'utilité publique."),
    ],
)
def test_foncier_avec_personne_publique(intitule, organisme, description):
    assert filtrer(offre(intitule, description, organisme)).domaines == (FONCIER,)


def test_foncier_prive_refuse():
    resultat = filtrer(offre("Juriste foncier", "Achat de terrains pour nos programmes.", "Promoteur SA"))
    assert not resultat.accepte


def test_plusieurs_domaines():
    resultat = filtrer(offre("Juriste droit public et marchés publics"))
    assert resultat.domaines == (COMMANDE_PUBLIQUE, DROIT_PUBLIC)


def test_offre_hors_zone_refusee():
    bonne = offre("Juriste droit public")
    assert filtrer(bonne).accepte
    resultat = filtrer(replace(bonne, ville="Marseille"))
    assert not resultat.accepte and "hors zone" in resultat.motif


def test_premier_tri_sans_description():
    assert est_poste_juriste(offre("Juriste H/F"))
    assert not est_poste_juriste(offre("Avocat droit public"))
    assert not est_poste_juriste(offre("Stage juriste"))


def test_motif_de_rejet_renseigne():
    assert filtrer(offre("Comptable")).motif
