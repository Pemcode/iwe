"""Cas limites rencontrés en révisant le module matériaux et soudage (S54)."""

import re

import pytest
from test_tth_publiee import site_publie


@pytest.fixture
def ouvrir(site_publie):
    browser, base = site_publie
    page = browser.new_page(viewport={"width": 1366, "height": 768})
    page.route("https://**/*", lambda route: route.abort())

    def cours(url):
        page.goto(base + "iwe/" + url + ".html")
        page.evaluate("document.fonts.ready")
        return page

    yield cours
    page.close()


PLOMB_ETAIN = "Metallurgie/00-diagramme-plomb-etain"
SOUDAGE = "Metallurgie/03-martensite-traitements-thermiques-soudage"


def test_charge_nulle_invalide_les_vues_liees(ouvrir):
    page = ouvrir(PLOMB_ETAIN)
    page.fill("#mSnN", "0")
    assert "Métal pur" in page.inner_text("#type2")
    page.fill("#mPbN", "0")
    assert "Métal pur" not in page.inner_text("#type2")
    for sel in ("#d2", "#d3", "#lev4"):
        assert not page.is_visible(sel)
    page.fill("#mSnN", "53")
    assert page.is_visible("#d3") and page.is_visible("#lev4")


def test_palier_seulement_si_du_liquide_subsiste(ouvrir):
    page = ouvrir(PLOMB_ETAIN)
    for sn, pb in [("18.3", "81.7"), ("97.8", "2.2")]:
        page.fill("#mSnN", sn)
        page.fill("#mPbN", pb)
        assert "sans palier" in page.inner_text("#type2")
        assert "palier" not in page.text_content("#d3")
    page.fill("#mSnN", "61.8")
    page.fill("#mPbN", "38.2")
    assert "hypoeutectique" in page.inner_text("#type2")
    page.locator("#s2 .presets button").filter(has_text="Eutectique").click()
    assert "100 %" in " ".join(page.inner_text("#type2").split())


@pytest.mark.parametrize("svg,bouton", [("#d2", "#s2 .presets button:nth-child(2)"),
                                        ("#morph", '[data-f="wid"]')])
def test_legendes_lisibles_dans_le_cadre(ouvrir, svg, bouton):
    page = ouvrir(PLOMB_ETAIN if svg == "#d2" else "Metallurgie/02-cinetique-ttt-trc-elements-addition")
    page.click(bouton)
    hors_cadre = page.locator(svg).evaluate("""s => {
        const r = s.getBoundingClientRect();
        return [...s.querySelectorAll('text')].filter(t => {
            const b = t.getBoundingClientRect();
            return b.width && (b.right > r.right+1 || b.left < r.left-1 ||
                               b.bottom > r.bottom+1 || b.top < r.top-1);
        }).map(t => t.textContent)
    }""")
    assert not hors_cadre


def test_cet_admissible_ne_suffit_pas_pour_prechauffer(ouvrir):
    page = ouvrir(SOUDAGE)
    assert "70" in page.inner_text("#pRes")
    # 0,34 % C et 1,4 % Mn donnent un CET de 0,48 mais trop de carbone.
    page.fill("#peC", "0.34")
    bilan = page.inner_text("#pRes")
    assert "0,48" in bilan and "hors domaine" in bilan
    assert "°C" not in bilan and "sans / avec" not in bilan
    page.fill("#peC", "0.32")
    assert "°C" in page.inner_text("#pRes")
    page.fill("#peMn", "0.4")
    assert "hors domaine" in page.inner_text("#pRes")


def test_pas_de_temperature_prescrite_pour_le_42crmo4(ouvrir):
    page = ouvrir("Soudabilite/02-fissuration-froid-prechauffage")
    page.click('#m5g [data-g="crmo"]')
    assert "hors domaine" in page.inner_text("#m5r")
    assert not re.search(r"\d\s*°C", page.text_content("#m5svg") + page.inner_text("#m5r"))
    page.click('#m5g [data-g="s355"]')
    assert "112" in page.inner_text("#m5r")


@pytest.mark.parametrize("url", [
    "Rupture/04-tenacite-ctod-j-fad",
    "Inox/01-carte-dangers-fissurations",
    "Fontes/01-graphite-cementite-metallurgie",
])
def test_manipulations_en_paysage(ouvrir, url):
    page = ouvrir(url)
    labs = page.locator(".lab")
    assert labs.count()
    for mode in ("ouvert", "replié"):
        if mode == "replié":
            page.click("[data-wiki-panel=fold]")
            page.wait_for_timeout(450)
        hauteurs = labs.evaluate_all("ls => ls.map(l => [l.id, l.offsetHeight])")
        assert not [(i, h) for i, h in hauteurs if h > 768], mode


def test_charpy_deux_jeux_de_meme_moyenne_et_meme_minimum(ouvrir):
    page = ouvrir("Essais/04-essais-joints-soudes")
    # 30 J de moyenne et 20 J au minimum dans les deux cas.
    # Le deuxième jeu comporte deux valeurs inférieures à 27 J.
    mesures = page.locator('#m5 .ctrl:has(label:text("KV")) input')
    assert mesures.count() == 3
    for valeurs, verdict in [((20, 30, 40), "qualifié"), ((20, 25, 45), "refusé"),
                             ((19, 27, 35), "qualifié"), ((18, 27, 36), "refusé")]:
        for i, joules in enumerate(valeurs):
            mesures.nth(i).fill(str(joules))
        assert verdict in page.inner_text("#m5r")
    page.click('#m5g [data-g="kv"]')
    assert "31,7" in page.text_content("#m5svg")
    assert "refusé" in page.inner_text("#m5r")


def test_fonte_maintenue_au_dessus_de_500_degres(ouvrir):
    page = ouvrir("Fontes/03-soudage-metallurgie-joint")
    page.fill("#m4T", "400")
    assert "29,8" in page.inner_text("#m4r")
    for prechauffage in ("500", "600"):
        page.fill("#m4T", prechauffage)
        bilan = page.inner_text("#m4r")
        assert "hors domaine" in bilan and "∞" not in bilan and "HV" not in bilan


def test_apres_rupture_pas_de_vitesse_de_propagation(ouvrir):
    page = ouvrir("Fatigue/04-propagation-loi-paris")
    page.fill("#m3k", "100")
    bilan = page.inner_text("#m3r_")
    assert "rupture" in bilan and "m/cycle" not in bilan
    page.fill("#m3k", "50")
    assert "m/cycle" in page.inner_text("#m3r_")


def test_cryogenie_limite_du_modele_ferritique(ouvrir):
    page = ouvrir("Cryogenie/01-aciers-cryogeniques")
    page.fill("#m1T", "-200")
    assert "928" in page.inner_text("#m1r")
    page.fill("#m1T", "-201")
    bilan = page.inner_text("#m1r")
    assert "hors domaine" in bilan and "2 000 MPa" not in bilan
    assert "propane" in page.text_content("#m1svg")


@pytest.mark.parametrize("url", [
    "Inox/01-carte-dangers-fissurations",
    "Cryogenie/01-aciers-cryogeniques",
    "Construction/01-aciers-non-allies",
    "Conception/01-types-joints-preparations",
])
def test_fiche_complete_sur_une_feuille_a4(ouvrir, url):
    page = ouvrir(url)
    page.evaluate("window.print = () => {}")
    page.click("#printFiche")
    page.emulate_media(media="print")
    assert page.locator("#fiche .fiche > div:visible").count() == 9
    # Compter les objets Page du PDF produit par Chromium, sans compter l'arbre Pages.
    pdf = page.pdf(format="A4", print_background=True)
    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
