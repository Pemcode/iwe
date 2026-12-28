"""Rejoindre le bon cours depuis les séances de conception et de contrôle."""

import json

from conftest import copy_real_project
from wiki.build import build, link
from wiki.catalogue import CourseHTML


def test_conception_et_radiographie_du_planning_aux_chapitres(tmp_path):
    catalogue, plan = copy_real_project(tmp_path, planning=True)
    sujets = {s["id"]: s["supports"] for s in plan["sujets"]}
    parcours = [
        ("conception-03", ["3-4-principe-conception", "3-3-base-conception"], "c2"),
        ("conception-04", ["3-6-comp-structure"], "c4"),
        ("conception-05", ["3-6-conception", "3-6-conception-des-structures"], "c5"),
        ("cnd-01", ["4-8-cnd-radio", "controles-non-destructifs"], "c5"),
    ]
    for ident, seances, _ in parcours:
        for sujet in seances:
            assert {"cours": ident} in sujets[sujet], sujet

    cours = {c["id"]: c for c in catalogue["cours"]}
    assert next(m for m in catalogue["matieres"] if m["id"] == "cnd")["module"] == "fabrication"
    site = build(tmp_path)
    recherche = json.loads((site / "assets/recherche.json").read_text(encoding="utf-8"))

    def liens(page):
        analyse = CourseHTML()
        analyse.feed((site / page).read_text(encoding="utf-8"))
        return analyse.links

    planning = liens("planning.html")
    for ident, _, chapitre in parcours:
        page = cours[ident]["url"]
        matiere = cours[ident]["matiere"]
        assert page in planning
        assert "../" + page in liens(f"matieres/{matiere}.html")
        assert any(r["url"] == f"{page}#{chapitre}" for r in recherche)
    for numero in (3, 4, 5):
        avant = cours[f"conception-{numero - 1:02}"]["url"]
        apres = cours[f"conception-{numero:02}"]["url"]
        assert link(avant, apres) in liens(avant)
        assert link(apres, avant) in liens(apres)
