"""S55 – Retrouver la série sur le nickel depuis le planning et la recherche."""
import json
import re

from conftest import copy_real_project
from wiki.build import build, link
from wiki.catalogue import CourseHTML


def test_nickel_du_planning_aux_deux_cours(tmp_path):
    catalogue, plan = copy_real_project(tmp_path, planning=True)
    sujets = {s["id"]: s["supports"] for s in plan["sujets"]}
    assert sujets["2-19-nickel"] == [{"cours": "nickel-01"}, {"cours": "nickel-02"}]
    assert next(m for m in catalogue["matieres"] if m["id"] == "nickel")["module"] == "materiaux"
    site = build(tmp_path)

    def liens(page):
        analyse = CourseHTML()
        analyse.feed((site / page).read_text(encoding="utf-8"))
        return analyse.links

    premier = "Nickel/01-familles-metallurgie.html"
    second = "Nickel/02-soudabilite-procedes.html"
    recherche = json.loads((site / "assets/recherche.json").read_text(encoding="utf-8"))
    sections = json.loads((site / "assets/chat-extraits.json").read_text(encoding="utf-8"))
    for cours, url, chapitre in [
        ("nickel-01", premier, "c3"), ("nickel-02", second, "c4")
    ]:
        assert url in liens("planning.html")
        assert "../" + url in liens("matieres/nickel.html")
        assert any(r["cours_id"] == cours and r["url"] == f"{url}#{chapitre}" for r in recherche)
        # Le lecteur hors ligne repère le code dans la ligne « sujet du planning ».
        intro = next(s["texte"] for s in sections if s["id"] == cours.upper() + "-AVANT")
        assert re.search(r"sujets? du planning[^\n]{0,300}\b2\.19\b", intro, re.I), cours
    assert link(premier, second) in liens(premier)
    assert link(second, premier) in liens(second)
