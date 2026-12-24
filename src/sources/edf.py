"""Groupe EDF, avec Dalkia, Framatome et Enedis : flux RSS publics."""

from src.modele import Offre
from src.sources.web import compacter, lire_flux, texte_html

NOM = "EDF"
FLUX_EDF = "https://edf-recrute.talent-soft.com/handlers/offerRss.ashx?LCID=1036"
FLUX_ENEDIS = "https://enedis-recrute.talent-soft.com/handlers/offerRss.ashx?LCID=1036"
# Chaque flux est limité à 20 offres : les flux juridiques complètent le général.
FLUX = (
    FLUX_EDF,
    f"{FLUX_EDF}&Rss_Specialisation=2446",  # Juridique
    f"{FLUX_EDF}&Rss_Specialisation=35004",  # Économie, droit, juridique
    f"{FLUX_ENEDIS}&Rss_JobFamily=33938",  # Juridique
    f"{FLUX_ENEDIS}&Rss_Profile=35282",  # Affaires juridiques
)
URL_OFFRE = "https://www.edf.fr/edf-recrute/offre/detail/{reference}"
FILIALES = {"DKA": "Dalkia (groupe EDF)", "FRA": "Framatome (groupe EDF)"}


def collecter() -> list[Offre]:
    offres = {}
    for flux in FLUX:
        for item in lire_flux(flux):
            reference, _, intitule = compacter(item.findtext("title")).partition(" - ")
            # Catégories, dans l'ordre : métier, contrat, puis lieu s'il est connu.
            categories = [compacter(c.text) for c in item.findall("category")]
            employeur = "Enedis" if flux.startswith(FLUX_ENEDIS) else "Groupe EDF"
            offres[reference] = Offre(
                id=f"edf:{reference}",
                source=NOM,
                intitule=intitule,
                organisme=FILIALES.get(reference.split("-")[0], employeur),
                ville=categories[2] if len(categories) > 2 else "Non précisée",
                type_contrat=categories[1] if len(categories) > 1 else "Non précisé",
                lien=URL_OFFRE.format(reference=reference),
                description=texte_html(item.findtext("description")),
            )
    return list(offres.values())


def completer(offre: Offre) -> Offre:
    return offre  # le flux contient déjà la fiche entière
