"""Vérifier deux distinctions importantes des exercices IWE de conception et de RT."""

import pytest
from test_tth_publiee import site_publie


@pytest.fixture
def lire(site_publie):
    browser, base = site_publie
    page = browser.new_page(viewport={"width": 1366, "height": 768})
    page.route("https://**/*", lambda route: route.abort())

    def ouvrir(url):
        page.goto(base + "iwe/" + url)
        return page

    yield ouvrir
    page.close()


def test_ductilite_sismique_et_classe_execution(lire):
    page = lire("Conception/05-concevoir-construction-soudee.html")
    for chargement, classes in [("DCL", [1, 2, 3]), ("DCM", [2, 3, 3])]:
        choix = page.locator("#m5f button").filter(has_text=chargement)
        assert choix.count() == 1
        choix.click()
        for cc, exc in enumerate(classes, start=1):
            page.click(f'#m5c [data-c="{cc}"]')
            assert f"EXC{exc}" in page.inner_text("#m5r")
            assert chargement in page.inner_text("#m5msg")


def test_debit_dans_une_direction_et_dose_sur_une_heure(lire):
    page = lire("CND/01-radiographie-soudures.html")
    page.click('#m2s [data-s="Ir"]')
    page.fill("#m2a", "1000")
    for cda, distance in [(0, 72), (4, 18)]:
        page.fill("#m2n", str(cda))
        assert f"{distance} m" in page.inner_text("#m2r").replace("\xa0", " ").replace("\u202f", " ")
        assert "balisage" not in page.text_content("#m2svg")
        assert "25 µSv/h" in page.text_content("#m2svg")
    assert "sur une heure" in page.inner_text("#m2msg")


def test_gorge_minimale_pour_chaque_methode(lire):
    page = lire("Conception/03-calculer-soudures.html")
    page.click('#m2s [data-s="S235"]')
    page.fill("#m2t", "90")
    for effort, valeurs in [
        ("200", ["3,00", "3,00"]),
        ("650", ["3,00", "3,13"]),
        ("1000", ["3,93", "4,81"]),
    ]:
        page.fill("#m2f", effort)
        lectures = page.locator("#m2r span").all_text_contents()
        assert all(attendu in lecture for attendu, lecture in zip(valeurs, lectures[:2], strict=True))
