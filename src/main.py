"""Veille : collecte, filtre, déduplication, envoi.

python -m src.main                   lancement normal
python -m src.main --apercu          affiche le tri, sans envoyer ni enregistrer
python -m src.main --test-telegram   envoie un message d'essai
"""

import argparse
import sys
from pathlib import Path

import requests

from src import telegram
from src.filtre import est_poste_juriste, filtrer
from src.sources import (
    edf,
    emploi_territorial,
    engie,
    service_public,
    totalenergies,
    village_justice,
)
from src.stockage import Memoire

FICHIER = Path(__file__).resolve().parent.parent / "data" / "offres_vues.json"
# Chaque source fournit NOM, collecter() -> offres du flux, et
# completer(offre) -> offre enrichie avec sa fiche détaillée.
SOURCES = (service_public, emploi_territorial, village_justice, edf, engie, totalenergies)


def _avertir(message: str) -> None:
    print(f"::warning::{message}")  # visible en jaune dans GitHub Actions


def _postes_par_source():
    """Renvoie les postes de juriste par source ; None si la source est en panne."""
    for source in SOURCES:
        try:
            yield source, [offre for offre in source.collecter() if est_poste_juriste(offre)]
        except Exception as erreur:  # une source en panne ne bloque pas les autres
            _avertir(f"[{source.NOM}] en panne : {type(erreur).__name__} : {erreur}")
            yield source, None


def _completer(source, offre):
    """Renvoie l'offre complète, ou None si sa fiche est illisible pour l'instant."""
    try:
        return source.completer(offre)
    except requests.HTTPError as erreur:
        if erreur.response is not None and erreur.response.status_code in (404, 410):
            return offre  # fiche retirée : on juge sur le contenu du flux
        _avertir(f"[{source.NOM}] {offre.id} : {erreur}")
    except Exception as erreur:
        _avertir(f"[{source.NOM}] {offre.id} : {type(erreur).__name__} : {erreur}")
    return None


def apercu() -> int:
    for source, offres in _postes_par_source():
        if offres is None:
            continue
        completes = [c for c in (_completer(source, offre) for offre in offres) if c]
        tri = [(offre, filtrer(offre)) for offre in completes]
        acceptees = sum(resultat.accepte for _, resultat in tri)
        print(f"[{source.NOM}] {len(tri)} postes de juriste, {acceptees} acceptés")
        for offre, resultat in sorted(tri, key=lambda couple: not couple[1].accepte):
            verdict, raison = ("OUI", ", ".join(resultat.domaines)) if resultat.accepte else ("NON", resultat.motif)
            print(f"  {verdict} | {offre.intitule} | {offre.organisme} | {raison} | {offre.lien}")
    return 0


def veiller(chemin: Path = FICHIER) -> int:
    """Renvoie 1 si toutes les sources sont en panne ou si un envoi a échoué."""
    memoire = Memoire(chemin)
    sources_lues = 0
    echec_envoi = False
    for source, offres in _postes_par_source():
        if offres is None:
            continue
        sources_lues += 1
        nouvelles = [offre for offre in offres if offre.id not in memoire.offres]

        if source.NOM not in memoire.sources:
            for offre in nouvelles:
                memoire.ajouter(offre.id)
            memoire.sources.append(source.NOM)
            memoire.enregistrer()
            print(f"[{source.NOM}] Premier passage : {len(nouvelles)} offres existantes enregistrées sans envoi")
            continue

        envoyees = 0
        for offre in nouvelles:
            complete = _completer(source, offre)
            if complete is None:
                continue  # non mémorisée : retentée au prochain passage
            resultat = filtrer(complete)
            if resultat.accepte:
                try:
                    telegram.envoyer(telegram.formater(complete, resultat.domaines))
                except telegram.ErreurTelegram as erreur:
                    _avertir(f"[Telegram] {offre.id} non envoyée : {erreur}")
                    echec_envoi = True
                    continue
                envoyees += 1
            memoire.ajouter(offre.id)
            memoire.enregistrer()  # un arrêt brutal ne provoque pas de doublon
        print(f"[{source.NOM}] {len(offres)} postes de juriste, {len(nouvelles)} nouveaux, {envoyees} envoyés")
    return 1 if echec_envoi or not sources_lues else 0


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
