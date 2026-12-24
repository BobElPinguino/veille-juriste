"""Filtre strict : juriste uniquement, domaines et lieux acceptés uniquement.

Toutes les expressions régulières s'appliquent à du texte normalisé :
minuscules, sans accents, ponctuation remplacée par des espaces.
"""

import re
from dataclasses import dataclass

from src.lieu import lieu_accepte
from src.modele import Offre
from src.texte import normaliser

DROIT_PUBLIC_AFFAIRES = "Droit public des affaires"
COMMANDE_PUBLIQUE = "Droit de la commande publique"
ENERGIE = "Droit de l'énergie"
FONCIER = "Droit foncier (personne publique)"
DROIT_PUBLIC = "Droit public général"


@dataclass(frozen=True)
class Resultat:
    accepte: bool
    domaines: tuple[str, ...] = ()
    motif: str = ""


# --- Poste -----------------------------------------------------------------

JURISTE = re.compile(r"\bjuristes?\b")
# Un juriste qui travaille en cabinet d'avocats reste un juriste.
CABINET_AVOCATS = re.compile(r"\bcabinets? d avocats?\b")
AVOCAT = re.compile(r"\bavocat(?:e|s|es)?\b")
STAGE_ALTERNANCE = re.compile(
    r"\b(?:stages?|stagiaires?|alternances?|alternante?s?|apprentie?s?"
    r"|apprentissage|professionnalisation)\b"
)
# Dans la description, « encadrer un stagiaire » ne doit pas exclure l'offre :
# seules les formules qui qualifient le poste lui-même comptent.
STAGE_ALTERNANCE_DESCRIPTION = re.compile(
    r"\boffre de stage\b|\bstage conventionne\b"
    r"|\bcontrat (?:d apprentissage|de professionnalisation)\b"
    r"|\b(?:contrat|poste|offre) (?:en|d) alternance\b"
)

# --- Domaines acceptés -----------------------------------------------------

RE_PUBLIC_AFFAIRES = re.compile(r"\bdroit public des affaires\b")
RE_COMMANDE_PUBLIQUE = re.compile(
    r"\bcommandes? publiques?\b|\bmarches? publics?\b|\bachats? publics?\b"
    r"|\bcontrats publics\b|\b(?:delegations?|concessions?) de services? publics?\b"
)
RE_ENERGIE = re.compile(
    r"\bdroit (?:de l energie|des energies|de l electricite|du gaz)\b"
    r"|\bdroit (?:(?:de l|de la|du|des) \w+ ){1,3}et de l energie\b"
    r"|\bcode de l energie\b|\b(?:regulation|reglementation) de l energie\b"
)
# « Énergie » seul ne vaut que dans l'intitulé, rattaché au mot « juriste ».
RE_ENERGIE_INTITULE = re.compile(
    r"\bjuristes? (?:(?:h|f|e|en|droit|de|des|du|l|junior|senior|confirmee?"
    r"|contrats?|projets?|regulation) )*energies?\b"
)
RE_FONCIER = re.compile(
    r"\bdroit foncier\b|\b(?:affaires|maitrise) foncieres?\b"
    r"|\bdomanialite publique\b|\bdroit de l expropriation\b"
)
RE_FONCIER_INTITULE = re.compile(r"\bfonci(?:er|ers|ere|eres)\b|\bexpropriations?\b|\bdomanialite\b")
RE_DROIT_PUBLIC = re.compile(
    r"\bdroit public\b|\bdroit administratif\b|\bcontentieux administratif\b"
    r"|\bdroit des collectivites\b"
)

# Lien avec une personne publique, exigé pour le foncier.
RE_LIEN_PUBLIC = re.compile(
    r"\bdomaine public\b|\bdomanialite\b|\bexpropriations?\b|\bpreemption\b"
    r"|\butilite publique\b|\bpersonnes? publiques?\b|\bcollectivites?\b"
)
RE_ORGANISME_PUBLIC = re.compile(
    r"\b(?:mairie|ville|commune|metropole|departement|region|prefecture|ministere"
    r"|communaute (?:de communes|d agglomeration|urbaine)|conseil (?:departemental|regional)"
    r"|etablissement public|epf|syndicat mixte|office public)\b"
)

# --- Faux positifs ---------------------------------------------------------

# « Agent contractuel de droit public » décrit un statut, pas un domaine.
STATUT_DROIT_PUBLIC = re.compile(
    r"\b(?:contrat|cdd|cdi|contractuel(?:le|s|les)?|agents?|salaries?|statut|morales?"
    r"|etablissements?|organismes?|determinee|indeterminee) de droit public\b"
)
# « Bac+5 en droit public ou privé » est une formation générique.
DROIT_PUBLIC_OU_PRIVE = re.compile(
    r"\bdroit (?:public (?:et |ou )*(?:en |du |de )?(?:droit )?prive"
    r"|prive (?:et |ou )*(?:en |du |de )?(?:droit )?public)\b"
)
# « Des notions de commande publique seraient un plus » : domaine accessoire.
ACCESSOIRE = re.compile(r"\bun (?:vrai |reel )?(?:plus(?! grand)|atout)\b|\bappreciee?s?\b")

# Si l'intitulé affiche l'une de ces spécialités sans domaine accepté,
# une mention dans la description ne suffit pas à repêcher l'offre.
SPECIALITE_EXCLUE = re.compile(
    r"\bdroit (?:des affaires|prive|commercial|penal|civil|bancaire|boursier)\b"
    r"|\bjuriste (?:d )?affaires\b|\bsocial\b|\bdroit du travail\b|\bsocietes\b|\bcorporate\b"
    r"|\bfiscal(?:e|iste|ite)?\b|\bpropriete (?:intellectuelle|industrielle)\b"
    r"|\bmarques\b|\bbrevets\b|\brgpd\b|\bdpo\b|\bdonnees personnelles\b"
    r"|\bprotection des donnees\b|\binformatique et libertes\b"
    r"|\bbanque\b|\bbancaire\b|\bassurances?\b|\bfinanciere?s?\b|\bconsommation\b"
    r"|\bcontrats commerciaux\b|\bcompliance\b|\bconformite\b|\bnumerique\b|\bit\b"
    r"|\bsinistres?\b|\brecouvrement\b|\bnotarial\b|\bconcurrence\b|\bcopropriete\b"
    r"|\bressources humaines\b|\brh\b"
)


def _retirer_organisme(texte: str, organisme: str) -> str:
    """L'employeur n'est pas un domaine : son nom ne doit rien déclencher."""
    if len(organisme) < 3:
        return texte
    return re.sub(rf"\b{re.escape(organisme)}\b", " | ", texte)


def _preparer_description(description: str) -> str:
    """Normalise phrase par phrase et retire les mentions accessoires."""
    phrases = []
    for phrase in re.split(r"[.;!?•\n]+", description):
        propositions = (normaliser(p) for p in phrase.split(","))
        phrases.append(" ".join(p for p in propositions if p and not ACCESSOIRE.search(p)))
    # Le séparateur empêche une expression de chevaucher deux phrases.
    return " | ".join(p for p in phrases if p)


def _detecter(texte: str, lien_public: bool, intitule: bool) -> tuple[str, ...]:
    domaines = []
    if RE_PUBLIC_AFFAIRES.search(texte):
        domaines.append(DROIT_PUBLIC_AFFAIRES)
        texte = RE_PUBLIC_AFFAIRES.sub(" | ", texte)
    if RE_COMMANDE_PUBLIQUE.search(texte):
        domaines.append(COMMANDE_PUBLIQUE)
    if RE_ENERGIE.search(texte) or (intitule and RE_ENERGIE_INTITULE.search(texte)):
        domaines.append(ENERGIE)
    foncier = RE_FONCIER.search(texte) or (intitule and RE_FONCIER_INTITULE.search(texte))
    if foncier and lien_public:
        domaines.append(FONCIER)
    if RE_DROIT_PUBLIC.search(texte):
        domaines.append(DROIT_PUBLIC)
    return tuple(domaines)


def _motif_poste(offre: Offre, intitule: str) -> str:
    """Motif de rejet lié au poste, ou chaîne vide si c'est bien un poste de juriste."""
    if not JURISTE.search(intitule):
        return "intitulé sans « juriste »"
    if AVOCAT.search(CABINET_AVOCATS.sub(" ", intitule)):
        return "poste d'avocat"
    if STAGE_ALTERNANCE.search(intitule) or STAGE_ALTERNANCE.search(normaliser(offre.type_contrat)):
        return "stage ou alternance"
    return ""


def est_poste_juriste(offre: Offre) -> bool:
    """Premier tri sans la description, pour ne lire que les fiches utiles."""
    organisme = normaliser(offre.organisme)
    return not _motif_poste(offre, _retirer_organisme(normaliser(offre.intitule), organisme))


def filtrer(offre: Offre) -> Resultat:
    """Décide si l'offre passe, avec les domaines détectés ou le motif de rejet."""
    resultat = _filtrer_poste_et_domaine(offre)
    if resultat.accepte and not lieu_accepte(offre.ville):
        return Resultat(False, motif=f"hors zone : {offre.ville}")
    return resultat


def _filtrer_poste_et_domaine(offre: Offre) -> Resultat:
    organisme = normaliser(offre.organisme)
    intitule = _retirer_organisme(normaliser(offre.intitule), organisme)
    description = _retirer_organisme(_preparer_description(offre.description), organisme)

    motif = _motif_poste(offre, intitule)
    if motif:
        return Resultat(False, motif=motif)
    if STAGE_ALTERNANCE_DESCRIPTION.search(description):
        return Resultat(False, motif="stage ou alternance")

    lien_public = bool(
        RE_LIEN_PUBLIC.search(intitule)
        or RE_LIEN_PUBLIC.search(description)
        or RE_ORGANISME_PUBLIC.search(organisme)
    )

    domaines = _detecter(intitule, lien_public, intitule=True)
    if domaines:
        return Resultat(True, domaines)
    if SPECIALITE_EXCLUE.search(intitule):
        return Resultat(False, motif="spécialité exclue dans l'intitulé")

    description = STATUT_DROIT_PUBLIC.sub(" | ", description)
    description = DROIT_PUBLIC_OU_PRIVE.sub(" | ", description)
    domaines = _detecter(description, lien_public, intitule=False)
    if domaines:
        return Resultat(True, domaines)
    return Resultat(False, motif="aucun domaine accepté")
