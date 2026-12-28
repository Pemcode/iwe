"""Cas limites des diagrammes interactifs des procédés, hors connexion."""

import json

import pytest
from playwright.sync_api import sync_playwright

from conftest import REPOSITORY


@pytest.fixture(scope="module")
def ouvrir():
    catalogue = json.loads((REPOSITORY / "catalogue-cours.json").read_text(encoding="utf-8"))
    sources = {c["id"]: REPOSITORY / c["fichier"] for c in catalogue["cours"]}
    with sync_playwright() as pw:
        navigateur = pw.chromium.launch()
        page = navigateur.new_page()
        page.route("https://**/*", lambda route: route.abort())

        def cours(ident, largeur=1366):
            page.set_viewport_size({"width": largeur, "height": 768})
            page.goto(sources[ident].as_uri())
            return page

        yield cours
        navigateur.close()


def test_arc_au_seuil_et_aux_forts_courants(ouvrir):
    page = ouvrir("fondamentaux-02")
    page.fill("#m5l", "2.5")
    page.fill("#m5s", "0.05")
    page.fill("#m5u", "27")
    assert "tangence" in page.inner_text("#m5r").lower()
    assert "75" in page.inner_text("#m5r")
    page.fill("#m5u", "100")
    page.fill("#m5s", "0.02")
    points = page.locator("#m5svg circle")
    assert points.count() >= 2
    assert points.evaluate_all("""points => points.every(p => {
        const x = p.cx.baseVal.value, largeur = p.ownerSVGElement.viewBox.baseVal.width;
        return x >= 0 && x <= largeur;
    })""")


@pytest.mark.parametrize("ident,lab,largeur", [
    ("flamme-coupage-01", "m2", 390),
    ("procedes-avances-04", "m4", 390),
    ("procedes-avances-04", "m3", 1366),
    ("fondamentaux-02", "m5", 1366),
    ("fondamentaux-03", "m4", 1366),
])
def test_legendes_lisibles(ouvrir, ident, lab, largeur):
    page = ouvrir(ident, largeur)
    if lab == "m3":
        page.fill("#m3a", "4")
    if ident == "fondamentaux-03":
        page.locator("#m4 button").filter(has_text="135 MAG").click()
    collisions = page.locator(f"#{lab}svg text").evaluate_all("""labels => {
        const contacts = [];
        labels.forEach((a, i) => {
            const r = a.getBoundingClientRect();
            for (const b of labels.slice(i+1)) {
                const s = b.getBoundingClientRect();
                const dx = Math.min(r.right,s.right) - Math.max(r.left,s.left);
                const dy = Math.min(r.bottom,s.bottom) - Math.max(r.top,s.top);
                if (dx > 3 && dy > Math.min(r.height,s.height)/2)
                    contacts.push([a.textContent, b.textContent]);
            }
        });
        return contacts;
    }""")
    assert not collisions
