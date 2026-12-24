"""Village de la Justice : flux RSS général des annonces."""

from dataclasses import replace

from src.modele import Offre
from src.sources.web import compacter, lire_flux, lire_page, texte_html

NOM = "Village de la Justice"
URL_FLUX = "https://www.village-justice.com/annonces/rss.php"


def collecter() -> list[Offre]:
    offres = []
    for item in lire_flux(URL_FLUX):
        lien = item.findtext("link").strip()
        offres.append(
            Offre(
                id=f"village-justice:{lien.rstrip('/').split('/')[-1]}",
                source=NOM,
                intitule=compacter(item.findtext("title")),
                organisme="Non précisé",
                ville="Non précisée",
                type_contrat="Non précisé",
                lien=lien,
                description=texte_html(item.findtext("description")),
            )
        )
    return offres


def completer(offre: Offre) -> Offre:
    """Le flux tronque la description : la fiche donne le texte entier."""
    page = lire_page(offre.lien)
    annonce = page.select_one(".styl_annonce")
    if annonce is None:
        raise ValueError(f"fiche illisible : {offre.lien}")
    champs = {}
    for ligne in page.select("ul.infos_annonces li"):
        nom, separateur, valeur = compacter(ligne.get_text(" ")).partition(" : ")
        if separateur:
            champs[nom] = valeur
    duree = champs.get("Durée de contrat (si CDD ou intérim ou stage)")
    return replace(
        offre,
        organisme=champs.get("Recruteur", offre.organisme),
        ville=champs.get("Région", offre.ville),
        type_contrat=f"Durée : {duree}" if duree else offre.type_contrat,
        description=annonce.get_text("\n"),
    )
