"""S52 : les nouveaux cours de matériaux prolongent les parcours existants."""
from functools import cache
import json
import re

from conftest import REPOSITORY, copy_real_project
from wiki.build import build, link
from wiki.catalogue import CourseHTML


DELIVERIES = {
    "soudabilite-01": "Soudabilite/01-cycle-thermique-structure-joint.html",
    "soudabilite-02": "Soudabilite/02-fissuration-froid-prechauffage.html",
    "soudabilite-03": "Soudabilite/03-fissuration-chaud-rechauffage-arrachement.html",
    "soudabilite-04": "Soudabilite/04-traitements-thermiques-apres-soudage.html",
    "non-ferreux-01": "NonFerreux/01-aluminium-procedes.html",
    "non-ferreux-02": "NonFerreux/02-souder-aluminium-sans-defaut.html",
    "non-ferreux-03": "NonFerreux/03-cuivre-alliages.html",
    "corrosion-usure-01": "CorrosionUsure/01-corrosion-metaux-soudures.html",
    "essais-04": "Essais/04-essais-joints-soudes.html",
    "met-04": "Metallurgie/04-cristaux-dislocations-durcissement.html",
    "met-05": "Metallurgie/05-acierie-certificat.html",
}


def test_materials_delivery_is_reachable_from_subjects_planning_and_search(tmp_path):
    data = json.loads((REPOSITORY / "catalogue-cours.json").read_text(encoding="utf-8"))
    courses = {c["id"]: c for c in data["cours"]}
    assert DELIVERIES.keys() <= courses.keys(), "Inscrire les onze cours de matériaux livrés."
    _, plan = copy_real_project(tmp_path, planning=True)
    output = build(tmp_path)

    @cache
    def html(url):
        return (output / url).read_text(encoding="utf-8")

    @cache
    def page(url):
        parsed = CourseHTML()
        parsed.feed(html(url))
        return parsed

    search = json.loads(html("assets/recherche.json"))
    excerpts = html("assets/chat-extraits.json")
    for ident, url in DELIVERIES.items():
        course = courses[ident]
        assert course["statut"] == "disponible" and course["url"] == url
        assert course["ordre"] == int(ident[-2:]) and course["repere"] == f"Cours {ident[-2:]}"
        assert "../" + url in page(f"matieres/{course['matiere']}.html").links
        for prerequisite in course["prerequis_conseilles"]:
            assert link(url, courses[prerequisite]["url"]) in page(url).links
        for chapter in range(1, 6):
            assert any(row["cours_id"] == ident and row["url"] == f"{url}#c{chapter}" for row in search)
            assert f"{ident}-c{chapter}".upper() in excerpts
        source = (REPOSITORY / course["fichier"]).read_text(encoding="utf-8")
        assert all(script in html(url) for script in re.findall(r"<script\b[^>]*>.*?</script>", source, re.S))

    for series in ([f"soudabilite-{n:02}" for n in range(1, 5)],
                   [f"non-ferreux-{n:02}" for n in range(1, 4)],
                   [f"essais-{n:02}" for n in range(1, 5)],
                   ["met-03", "met-04", "met-05"],
                   ["corrosion-usure-01", "corrosion-usure-02"]):
        for first, second in zip(series, series[1:]):
            a, b = courses[first]["url"], courses[second]["url"]
            assert re.search(r'<a rel="next" href="([^"]+)"', html(a)).group(1) == link(a, b)
            assert re.search(r'<a rel="prev" href="([^"]+)"', html(b)).group(1) == link(b, a)

    for ident, prerequisites in {
        "soudabilite-02": {"soudabilite-01"},
        "soudabilite-03": {"soudabilite-01", "soudabilite-02"},
        "soudabilite-04": {"soudabilite-02", "soudabilite-03"},
        "corrosion-usure-01": {"soudabilite-04"},
        "non-ferreux-02": {"non-ferreux-01", "soudabilite-01", "soudabilite-03"},
        "non-ferreux-03": {"non-ferreux-01", "non-ferreux-02", "corrosion-usure-01"},
    }.items():
        assert prerequisites <= set(courses[ident]["prerequis_conseilles"])

    topics = {t["id"]: t["supports"] for t in plan["sujets"]}
    for topic, ident, anchor in [
        ("2-5-structure-du-joint-soude", "soudabilite-01", None),
        ("2-5-structure-du-joint-soude", "soudabilite-02", "c3"),
        ("2-6-fissuration", "soudabilite-02", None),
        ("2-6-fissuration", "soudabilite-03", None),
        ("2-8-traitements-thermiques-des-materiaux", "soudabilite-04", None),
        ("2-23-essais-des-soudures", "essais-04", None),
        ("2-14-introduction-a-la-corrosion", "corrosion-usure-01", None),
        ("2-20-aluminium", "non-ferreux-01", None),
        ("2-20-aluminium", "non-ferreux-02", None),
        ("2-21-autres-materiaux", "non-ferreux-03", None),
        ("2-1-structures-et-proprietes-des-metaux", "met-04", None),
        ("2-4-elaboration-des-aciers", "met-05", None),
        ("2-4-classification-des-aciers", "met-05", "c4"),
    ]:
        support = {"cours": ident, **({"ancre": anchor} if anchor else {})}
        assert support in topics[topic]
        assert courses[ident]["url"] + (f"#{anchor}" if anchor else "") in page("planning.html").links
        if not anchor:
            assert all("ancre" not in s for s in topics[topic][:topics[topic].index(support)])
    # Les compléments déjà partagés restent accessibles après ajout des cours entiers.
    for topic, support in [
        ("2-1-structures-et-proprietes-des-metaux", {"cours": "met-01", "ancre": "s1"}),
        ("2-23-essais-des-soudures", {"cours": "cryogenie-01", "ancre": "c5"}),
        ("2-4-classification-des-aciers", {"cours": "alliage-01", "ancre": "c1"}),
    ]:
        assert support in topics[topic]
    materials = re.search(r'<section class="wiki-module" aria-labelledby="module-materiaux">.*?</section>', html("index.html"), re.S).group()
    for ident in ("soudabilite", "non-ferreux"):
        assert next(s for s in data["matieres"] if s["id"] == ident)["module"] == "materiaux"
        assert f'href="matieres/{ident}.html"' in materials
