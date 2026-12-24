import pytest

from src.sources import (
    edf,
    emploi_territorial,
    engie,
    service_public,
    totalenergies,
    village_justice,
    web,
)


@pytest.fixture
def site(monkeypatch):
    """Remplace le réseau par des pages fournies : {morceau d'URL: contenu}."""

    def installer(pages):
        def telecharger(url):
            return next(contenu for morceau, contenu in pages.items() if morceau in url).encode()

        monkeypatch.setattr(web, "telecharger", telecharger)
        monkeypatch.setattr(engie, "telecharger", telecharger)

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
    assert (offre.organisme, offre.ville, offre.type_contrat) == ("GERS", "Auch (32)", "Emploi permanent")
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


@pytest.mark.parametrize("source", [emploi_territorial, engie, totalenergies, village_justice])
def test_fiche_dont_la_structure_a_change(site, source):
    site({"": "<p>autre page</p>"})
    offre = service_public.Offre("1", "S", "Juriste", "O", "V", "CDI", "https://x.fr")
    with pytest.raises(ValueError, match="fiche illisible"):
        source.completer(offre)


def test_edf(site):
    item = """<item><title>{0} - Juriste - contrats F/H</title><category>SUPPORT/Affaires juridiques</category>
      <category>CDI</category><category>Lille</category>
      <description>&lt;p&gt;Droit public&lt;/p&gt;</description></item>"""
    vide = flux("")
    site({"Rss_JobFamily": flux(item.format("2026-7")), "Rss_": vide, "edf-recrute": flux(item.format("DKA-REC-2026-1"))})
    dalkia, enedis = edf.collecter()
    assert (dalkia.id, dalkia.intitule) == ("edf:DKA-REC-2026-1", "Juriste - contrats F/H")
    assert (dalkia.organisme, dalkia.ville, dalkia.type_contrat) == ("Dalkia (groupe EDF)", "Lille", "CDI")
    assert dalkia.lien == "https://www.edf.fr/edf-recrute/offre/detail/DKA-REC-2026-1"
    assert "Droit public" in dalkia.description
    assert enedis.organisme == "Enedis"


def test_engie(site):
    plan = """<urlset><url><loc>https://jobs.engie.com/job/Paris-Juriste-Droit-Public-%28FH%29-75001/42/</loc></url>
      <url><loc>https://jobs.engie.com/content/Alertes/</loc></url></urlset>"""
    champs = ["Juriste Droit Public (F/H)", "Référence de l’offre: 1", "Paris, France, 75001", "ENGIE SA", "Juridique",
              "CDD", "Vos missions en droit public des affaires, au quotidien."]
    fiche = '<meta property="og:title" content="Juriste Droit Public (F/H)">' + "".join(
        f'<div class="joblayouttoken">{champ}</div>' for champ in champs)
    site({"sitemap": plan, "/job/": fiche})
    (offre,) = engie.collecter()
    assert (offre.id, offre.intitule) == ("engie:42", "Paris Juriste Droit Public (FH) 75001")
    complete = engie.completer(offre)
    assert complete.intitule == "Juriste Droit Public (F/H)"
    assert (complete.organisme, complete.ville, complete.type_contrat) == ("ENGIE SA", "Paris, France, 75001", "CDD")
    assert "droit public des affaires" in complete.description


def test_engie_plan_vide_est_une_panne(site):
    site({"sitemap": "<urlset></urlset>"})
    with pytest.raises(ValueError):
        engie.collecter()


def test_totalenergies(site):
    lien = "https://jobs.totalenergies.com/fr_FR/careers/JobDetail/Juriste/86911"
    fiche = """<main><script>droit public</script><dl><dt>Ville</dt><dd>COURBEVOIE</dd></dl>
      <dl><dt>Société employeur</dt><dd>TotalEnergies SE</dd></dl>
      <dl><dt>Type de contrat</dt><dd>CDI</dd></dl><p>Droit de l'énergie</p></main>"""
    site({"SearchJobs": f'<a href="{lien}">Juriste H/F</a><a href="{lien}"></a>', "JobDetail": fiche})
    (offre,) = totalenergies.collecter()
    assert (offre.id, offre.intitule) == ("totalenergies:86911", "Juriste H/F")
    complete = totalenergies.completer(offre)
    assert (complete.organisme, complete.ville, complete.type_contrat) == ("TotalEnergies SE", "COURBEVOIE", "CDI")
    assert "Droit de l'énergie" in complete.description and "droit public" not in complete.description


def test_totalenergies_sans_type_de_contrat(site):
    site({"JobDetail": "<main><dl><dt>Société employeur</dt><dd>HUTCHINSON SA</dd></dl></main>"})
    offre = service_public.Offre("1", "S", "Juriste", "O", "V", "Non précisé", "https://x.fr/JobDetail/1")
    assert totalenergies.completer(offre).type_contrat == "Non précisé"


def test_totalenergies_sans_societe(site):
    site({"JobDetail": "<main><dl><dt>Type de contrat</dt><dd>CDI</dd></dl></main>"})
    offre = service_public.Offre("1", "S", "Juriste", "TotalEnergies", "V", "Non précisé", "https://x.fr/JobDetail/1")
    assert totalenergies.completer(offre).organisme == "TotalEnergies"
