# Projet : Bot Telegram — Alertes Emploi Juriste

## Objectif
Envoyer instantanément sur Telegram toute nouvelle offre d'emploi de juriste correspondant STRICTEMENT aux domaines listés ci-dessous, avec le lien direct. Aucun autre domaine ne doit passer.

## Règles de filtrage (STRICTES)
- **Poste obligatoire** : Juriste uniquement (pas d'avocat, pas de stage, pas d'alternance).
- **Domaines ACCEPTÉS (au moins 1 requis)** :
  - Droit public général
  - Droit public des affaires
  - Droit de l'énergie
  - Droit foncier (en lien avec la personne publique)
  - Droit de la commande publique
- **Domaines EXCLUS** : Tout le reste, et particulièrement le droit des affaires classique/privé.
- **Lieux ACCEPTÉS** : toute l'Île-de-France, et 10 km autour de Bordeaux, Lyon, Toulouse, Le Havre et Lille, plus Pessac, Roubaix et Tourcoing. Lieu inconnu : refusé.

## Sources fiables uniquement
- Place de l'Emploi Public (gouv.fr)
- Village de la Justice
- Emploi-Territorial / Emploi-Collectivités
- Grands groupes énergie (EDF, Engie, Enedis, RTE, GRDF, TotalEnergies)

## Format de l'alerte Telegram
Juste l'essentiel :
- Source & Intitulé du poste
- Entreprise / Organisme
- Ville & Type de contrat
- Domaine détecté
- Lien direct vers l'offre

## Stack & Contraintes
- Python léger + Bot Telegram + GitHub Actions (tourne automatiquement 24h/24, gratuit).
- Fichier JSON de déduplication pour ne jamais envoyer deux fois la même offre.
- Répondre en français, concis, droit au but.