"""Veille : collecte, filtre, déduplication, envoi.

python -m src.main                   lancement normal
python -m src.main --apercu          affiche le tri, sans envoyer ni enregistrer
python -m src.main --test-telegram   envoie un message d'essai
"""

import argparse
import sys
from pathlib import Path

from src import telegram
from src.filtre import filtrer
from src.sources import france_travail
from src.stockage import Memoire

FICHIER = Path(__file__).resolve().parent.parent / "data" / "offres_vues.json"
SOURCES = {france_travail.NOM: france_travail.collecter}


def _collecter_tout():
    """Renvoie les offres par source ; None si la source est en panne."""
    for nom, collecter in SOURCES.items():
        try:
            yield nom, collecter()
        except Exception as erreur:  # une source en panne ne bloque pas les autres
            print(f"[{nom}] ERREUR {type(erreur).__name__} : {erreur}")
            yield nom, None


def apercu() -> int:
    code = 0
    for nom, offres in _collecter_tout():
        if offres is None:
            code = 1
            continue
        tri = [(offre, filtrer(offre)) for offre in offres]
        acceptees = [(o, r) for o, r in tri if r.accepte]
        print(f"[{nom}] {len(offres)} offres lues, {len(acceptees)} acceptées")
        for offre, resultat in acceptees:
            print(f"  OUI | {offre.intitule} | {', '.join(resultat.domaines)} | {offre.lien}")
        for offre, resultat in tri:
            if not resultat.accepte and "juriste" in offre.intitule.lower():
                print(f"  NON | {offre.intitule} | {resultat.motif} | {offre.lien}")
    return code


def veiller(chemin: Path = FICHIER) -> int:
    memoire = Memoire(chemin)
    code = 0
    for nom, offres in _collecter_tout():
        if offres is None:
            code = 1
            continue
        premiere_fois = nom not in memoire.sources
        envoyees = 0
        for offre in offres:
            resultat = filtrer(offre)
            if not resultat.accepte or offre.id in memoire.offres:
                continue
            if not premiere_fois:
                try:
                    telegram.envoyer(telegram.formater(offre, resultat.domaines))
                except telegram.ErreurTelegram as erreur:
                    # Offre non mémorisée : elle sera retentée au prochain passage.
                    print(f"[Telegram] {offre.id} non envoyée : {erreur}")
                    code = 1
                    continue
                envoyees += 1
            memoire.ajouter(offre.id)
            if not premiere_fois:
                memoire.enregistrer()  # un arrêt brutal ne provoque pas de doublon
        if premiere_fois:
            memoire.sources.append(nom)
            memoire.enregistrer()
            print(f"[{nom}] Premier passage : offres existantes enregistrées sans envoi")
        else:
            print(f"[{nom}] {len(offres)} offres lues, {envoyees} envoyées")
    return code


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    analyseur = argparse.ArgumentParser(description="Veille d'offres de juriste")
    groupe = analyseur.add_mutually_exclusive_group()
    groupe.add_argument("--apercu", action="store_true", help="affiche sans envoyer ni enregistrer")
    groupe.add_argument("--test-telegram", action="store_true", help="envoie un message d'essai")
    options = analyseur.parse_args()
    if options.apercu:
        return apercu()
    if options.test_telegram:
        telegram.envoyer("Veille juriste : le bot fonctionne.")
        print("Message d'essai envoyé")
        return 0
    return veiller()


if __name__ == "__main__":
    sys.exit(main())
