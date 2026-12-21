"""S55 – Exercices et micrographies du nickel dans le wiki publié."""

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


def test_nickel_dilatation_libre_et_retour_a_zero(ouvrir):
    page = ouvrir("Nickel/01-familles-metallurgie")
    page.locator("#m4g button").filter(has_text="Exercice 2").click()
    assert "1,650 mm" in page.inner_text("#m4r")
    page.fill("#m4t", "0")
    assert "0,000 mm" in page.inner_text("#m4r")
    assert "longueur initiale" in page.inner_text("#m4msg")


def test_nickel_energie_et_dilution_sur_deux_couches(ouvrir):
    page = ouvrir("Nickel/02-soudabilite-procedes")
    assert "0,72 kJ/mm" in page.inner_text("#m3r")
    page.locator("#m3g button").filter(has_text="Vitesse double").click()
    assert "0,36 kJ/mm" in page.inner_text("#m3r")
    page.locator("#m4g button").filter(has_text="Exercice 2").click()
    assert "6,30 %" in page.text_content("#m4svg")
    assert "8,19 %" in page.text_content("#m4svg")
    assert "C1 · sous la cible" in page.inner_text("#m4r")
    assert "C2 · cible atteinte" in page.inner_text("#m4r")
    page.fill("#m4d", "50")
    assert page.inner_text("#m4r").count("sous la cible") == 2


@pytest.mark.parametrize("slug", ["01-familles-metallurgie", "02-soudabilite-procedes"])
def test_micrographie_718_hors_ligne_et_au_clavier(ouvrir, slug):
    page = ouvrir("Nickel/" + slug)
    page.set_viewport_size({"width": 390, "height": 844})
    bouton = page.locator(".photo-open")
    bouton.focus()
    bouton.press("Enter")
    page.wait_for_function("document.querySelector('#photo-viewer[open] img')?.naturalWidth > 1000")
    page.click("#photo-zoom")
    assert page.get_attribute("#photo-zoom", "aria-pressed") == "true"
    page.keyboard.press("Escape")
    page.wait_for_selector("#photo-viewer", state="hidden")
    assert bouton.evaluate("e => document.activeElement === e")
