import pytest

from src.sources import emploi_territorial, service_public, village_justice, web


@pytest.fixture
def site(monkeypatch):
    """Remplace le réseau par des pages fournies : {morceau d'URL: contenu}."""

    def installer(pages):
        def telecharger(url):
            return next(contenu for morceau, contenu in pages.items() if morceau in url).encode()

        monkeypatch.setattr(web, "telecharger", telecharger)

    return installer


def flux(items):
    return f'<?xml version="1.0" encoding="utf-8"?><rss><channel>{items}</channel></rss>'


def test_flux_avec_esperluette_non_echappee(site):
    site({"rss": flux("<item><title>Juriste M&A &amp; énergie</title></item>")})
    assert web.lire_flux("rss")[0].findtext("title") == "Juriste M&A & énergie"


def test_service_public(site):
    item = """<item><link>https://choisirleservicepublic.gouv.fr/offre-emploi/{0}/?tracking=1&amp;idOrigine=502</link>
      <title>{0} - Juriste - marchés</title>
      <description>&lt;b&gt;Poste : &lt;/b&gt;Droit public&lt;br /&gt;Paris</description></item>"""
    fiche = """<ul><li class="ic--user"><span class="sr-only">Employeur : </span> Conseil d'État </li>
      <li class="ic--pin"><span class="sr-only">Localisation : </span>Paris</li></ul>
      <ul><li><span><strong>Nature de l’emploi</strong></span><span>Emploi ouvert aux contractuels</span></li></ul>"""
    site({"Rss_": flux(item.format("2026-1") + item.format("O032261222001095")), "offre-emploi": fiche})

    offres = service_public.collecter()
    # La même offre présente dans plusieurs flux ne sort qu'une fois, et une offre
    # territoriale porte le même identifiant que sur Emploi-Territorial.
    assert [o.id for o in offres] == ["service-public:2026-1", "emploi-territorial:O032261222001095"]
    assert offres[0].intitule == "Juriste - marchés"
    assert offres[0].lien == "https://choisirleservicepublic.gouv.fr/offre-emploi/2026-1/"
    assert "Droit public" in offres[0].description

    complete = service_public.completer(offres[0])
    assert (complete.organisme, complete.ville) == ("Conseil d'État", "Paris")
    assert complete.type_contrat == "Emploi ouvert aux contractuels"


def test_emploi_territorial(site):
    item = """<item><guid>https://www.emploi-territorial.fr/:O032261222001095</guid><title><![CDATA[Juriste]]></title>
      <link><![CDATA[https://www.emploi-territorial.fr/offre/o032-juriste?mtm_campaign=rss]]></link>
      <description><![CDATA[<div class="employeur"><strong>Employeur : </strong> GERS</div>
      <div class="metier"><strong>Métier(s) : </strong> Responsable juridique</div>
      <div class="typeemploi"><strong>Type d'emploi : </strong> Emploi permanent</div>
      <div class="lieutravail"><strong>Lieu de travail : </strong> Auch</div>]]></description></item>"""
    fiche = """<div class="offre-item-text"><div class="set-border-left-green">Énergie et droit public chez nous</div></div>
      <div class="offre-item-text"><div class="set-border-left-yellow">Marchés publics</div></div>"""
    site({"/rss": flux(item), "/offre/": fiche})

    offre = emploi_territorial.collecter()[0]
    assert offre.id == "emploi-territorial:O032261222001095"
    assert offre.lien == "https://www.emploi-territorial.fr/offre/o032-juriste"
    assert (offre.organisme, offre.ville, offre.type_contrat) == ("GERS", "Auch", "Emploi permanent")
    # La présentation de l'employeur ne doit pas compter comme domaine.
    assert emploi_territorial.completer(offre).description == "Responsable juridique\nMarchés publics"


def test_village_justice(site):
    item = """<item><title>Juriste énergie</title><description>Texte tronqué...</description>
      <link>https://www.village-justice.com/annonces/juriste-energie/offres/432277</link></item>"""
    fiche = """<div class="styl_annonce"><p>Droit de l'énergie</p></div>
      <ul class="infos_annonces"><li><b>Recruteur : </b>Cabinet X</li><li>Région : Paris ( Ile de France )</li>
      <li>Durée de contrat (si CDD ou intérim ou stage) : 6 mois</li></ul>"""
    site({"rss.php": flux(item), "/offres/": fiche})

    offre = village_justice.collecter()[0]
    assert offre.id == "village-justice:432277"
    complete = village_justice.completer(offre)
    assert (complete.organisme, complete.ville) == ("Cabinet X", "Paris ( Ile de France )")
    assert complete.type_contrat == "Durée : 6 mois"
    assert "Droit de l'énergie" in complete.description


@pytest.mark.parametrize("source", [emploi_territorial, village_justice])
def test_fiche_dont_la_structure_a_change(site, source):
    site({"": "<p>autre page</p>"})
    offre = service_public.Offre("1", "S", "Juriste", "O", "V", "CDI", "https://x.fr")
    with pytest.raises(ValueError, match="fiche illisible"):
        source.completer(offre)
