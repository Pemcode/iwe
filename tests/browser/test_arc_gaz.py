"""Rattachement au planning et cas limites du soudage sous protection gazeuse (S53)."""
import json
import re
from urllib.request import urlopen

import pytest
from test_tth_publiee import site_publie


@pytest.fixture
def ouvrir(site_publie):
    browser, base = site_publie
    page = browser.new_page()

    def cours(nom):
        page.goto(base + "iwe/ArcGaz/" + nom + ".html")
        return page

    yield cours
    page.close()


def texte(page, selecteur):
    return " ".join(page.locator(selecteur).inner_text().split())


def test_codes_iwe_dans_les_extraits_publies(site_publie):
    # Les lecteurs hors ligne repèrent le code après « sujet du planning ».
    _, base = site_publie
    with urlopen(base + "iwe/assets/chat-extraits.json", timeout=10) as response:
        sections = {row["id"]: row["texte"] for row in json.load(response)}
    for numero, code in enumerate(("1.6", "1.7", "1.8", "1.8", "1.12.1"), 1):
        avant = sections[f"ARC-GAZ-{numero:02}-AVANT"]
        ligne = re.search(r"sujets? du planning([^\n]{0,300})", avant, re.I)
        assert ligne and re.search(rf"\b{re.escape(code)}\b", ligne[1]), code


def test_gaz_composition_et_seuils(ouvrir):
    page = ouvrir("01-gaz-protection")
    for co2, groupe in [(5, "M12"), (15, "M20"), (16, "M21"), (25, "M21"), (26, "M31")]:
        page.fill("#m5c", str(co2))
        assert groupe in texte(page, "#m5r")
    page.fill("#m3c", "100")
    page.fill("#m3o", "2")
    assert "100 %" in texte(page, "#m3msg")
    assert "indice" not in texte(page, "#m3r")
    page.fill("#m3c", "0")
    assert "M13" in texte(page, "#m3r")


def test_tig_debouchage_sur_trois_millimetres(ouvrir):
    page = ouvrir("02-soudage-tig")
    page.fill("#m4i", "110")
    assert "2,7 mm" in texte(page, "#m4r")
    assert "manque de pénétration" in texte(page, "#m4r")
    page.fill("#m4i", "120")
    assert "pleine pénétration" in texte(page, "#m4r")
    page.fill("#m4v", "50")
    assert "3,0 mm" in texte(page, "#m4r")
    assert "risque de percer" in texte(page, "#m4r")


def test_mag_pulse_duree_et_periode(ouvrir):
    page = ouvrir("03-mig-mag-procede")
    page.fill("#m4f", "300")
    page.fill("#m4t", "4")
    assert "période" in texte(page, "#m4msg")
    assert "3,33 ms" in texte(page, "#m4r")
    assert "Imoy" not in texte(page, "#m4r")
    page.fill("#m4t", "3.2")
    assert "386 A" in texte(page, "#m4r")
    page.fill("#m4t", "2")
    page.fill("#m4f", "150")
    assert "162 A" in texte(page, "#m4r")


def test_fil_autoprotecteur_en_position(ouvrir):
    page = ouvrir("04-mig-mag-fils")
    page.click('#m5l [data-l="vent"]')
    page.click('#m5p [data-p="pos"]')
    assert "type Y" in texte(page, "#m5r")
    assert "type W" not in texte(page, "#m5r")


def test_plasma_comparaison_avec_le_tig_a_trois_mm(ouvrir):
    page = ouvrir("05-soudage-plasma")
    page.fill("#m4t", "3")
    assert "TIG : bord à bord, 1 passe" in texte(page, "#m4r")
    assert "un V" not in texte(page, "#m4msg")
    page.fill("#m4t", "12")
    assert "7 passes" in texte(page, "#m4r")
    assert "3 passes" in texte(page, "#m4r")
