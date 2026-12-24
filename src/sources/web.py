"""Accès web commun aux sources : téléchargement poli et lecture de flux RSS."""

import re
import time
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

ENTETES = {"User-Agent": "veille-emploi/1.0"}
DELAI = 30
ESPERLUETTE_NUE = re.compile(rb"&(?!(?:\w+|#\d+|#x[0-9a-fA-F]+);)")
PAUSE = 1  # seconde entre deux requêtes, pour ménager les sites


def telecharger(url: str) -> bytes:
    time.sleep(PAUSE)
    reponse = requests.get(url, headers=ENTETES, timeout=DELAI)
    reponse.raise_for_status()
    return reponse.content


def lire_flux(url: str) -> list[ET.Element]:
    # Certains flux contiennent des « & » non échappés (« M&A »), interdits en XML.
    contenu = ESPERLUETTE_NUE.sub(b"&amp;", telecharger(url))
    return ET.fromstring(contenu).findall(".//item")


def lire_page(url: str) -> BeautifulSoup:
    page = BeautifulSoup(telecharger(url), "html.parser")
    # Libellés réservés aux lecteurs d'écran (« Employeur : »).
    for libelle in page.select(".sr-only"):
        libelle.decompose()
    return page


def compacter(texte: str | None) -> str:
    return re.sub(r"\s+", " ", texte or "").strip()


def texte_html(html: str | None) -> str:
    """Texte d'un fragment HTML, en gardant les sauts de ligne utiles au filtre."""
    return BeautifulSoup(html or "", "html.parser").get_text("\n")
