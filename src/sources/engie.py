"""Engie : plan du site carrières, puis fiche de chaque offre."""

import re
from dataclasses import replace
from urllib.parse import unquote

from src.modele import Offre
from src.sources.web import compacter, lire_page, telecharger

NOM = "Engie"
# Le flux RSS du site est interdit aux robots, mais pas son plan.
URL_PLAN = "https://jobs.engie.com/sitemap.xml"
LIEN_OFFRE = re.compile(r"<loc>(https://jobs\.engie\.com/job/([^/<]+)/(\d+)/)</loc>")


def collecter() -> list[Offre]:
    liens = LIEN_OFFRE.findall(telecharger(URL_PLAN).decode("utf-8"))
    if not liens:
        raise ValueError("plan du site sans aucune offre")
    return [
        Offre(
            id=f"engie:{numero}",
            source=NOM,
            # Provisoire : « Ville Intitulé Code postal », le vrai titre est sur la fiche.
            intitule=unquote(titre).replace("-", " "),
            organisme=NOM,
            ville="Non précisée",
            type_contrat="Non précisé",
            lien=lien,
        )
        for lien, titre, numero in liens
    ]


def completer(offre: Offre) -> Offre:
    page = lire_page(offre.lien)
    titre = page.find("meta", property="og:title")
    blocs = [bloc.get_text("\n") for bloc in page.select(".joblayouttoken")]
    textes = [compacter(bloc) for bloc in blocs]
    # Les champs sans libellé suivent la référence dans un ordre fixe :
    # lieu, société, métier, contrat.
    reference = next((i for i, t in enumerate(textes) if t.startswith("Référence de l")), None)
    if titre is None or reference is None or len(textes) < reference + 5:
        raise ValueError(f"fiche illisible : {offre.lien}")
    lieu, societe, _, contrat = textes[reference + 1 : reference + 5]
    return replace(
        offre,
        intitule=compacter(titre["content"]),
        organisme=societe or offre.organisme,
        ville=lieu or offre.ville,
        type_contrat=contrat or offre.type_contrat,
        description=max(blocs, key=len),
    )
