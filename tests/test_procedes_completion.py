"""S51 : compléter les séries de procédés et ouvrir la matière Corrosion et usure."""
from functools import cache
import json
import re

from conftest import REPOSITORY, copy_real_project
from wiki.build import build, link
from wiki.catalogue import CourseHTML


DELIVERIES = {
    "fondamentaux-01": "Fondamentaux/01-panorama-iso-4063.html",
    "flamme-coupage-01": "FlammeCoupage/01-soudage-chauffage-gaz.html",
    "corrosion-usure-02": "CorrosionUsure/02-usure-rechargement.html",
    "procedes-avances-04": "ProcedesAvances/04-goujons-procedes-particuliers.html",
    "procedes-avances-05": "ProcedesAvances/05-soudage-mecanise-robotise.html",
    "procedes-avances-06": "ProcedesAvances/06-plastiques-ceramiques-composites.html",
}


def test_new_supports_complete_series_and_are_reachable_from_planning_and_search(tmp_path):
    data = json.loads((REPOSITORY / "catalogue-cours.json").read_text(encoding="utf-8"))
    courses = {c["id"]: c for c in data["cours"]}
    assert DELIVERIES.keys() <= courses.keys(), "Inscrire les six cours livrés."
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
        for chapter in range(1, 7 if ident == "procedes-avances-04" else 6):
            assert any(row["cours_id"] == ident and row["url"] == f"{url}#c{chapter}" for row in search)
            assert f"{ident}-c{chapter}".upper() in excerpts
        source = (REPOSITORY / course["fichier"]).read_text(encoding="utf-8")
        assert all(script in html(url) for script in re.findall(r"<script\b[^>]*>.*?</script>", source, re.S))

    for series in (["fondamentaux-01", "fondamentaux-02", "fondamentaux-03"],
                   ["flamme-coupage-01", "flamme-coupage-02"],
                   [f"procedes-avances-{n:02}" for n in range(1, 7)]):
        for first, second in zip(series, series[1:]):
            a, b = courses[first]["url"], courses[second]["url"]
            assert re.search(r'<a rel="next" href="([^"]+)"', html(a)).group(1) == link(a, b)
            assert re.search(r'<a rel="prev" href="([^"]+)"', html(b)).group(1) == link(b, a)
    assert "procedes-avances-04" in courses["procedes-avances-06"]["prerequis_conseilles"]

    topics = {t["id"]: t["supports"] for t in plan["sujets"]}
    for topic, ident, anchor in [
        ("1-1-introduction-a-la-technologie-du-soudage", "fondamentaux-01", None),
        ("1-2-soudage-chalumeau", "flamme-coupage-01", None),
        ("1-14-rechargement", "corrosion-usure-02", None),
        ("2-16-usure", "corrosion-usure-02", None),
        ("1-15-robotisation", "procedes-avances-05", None),
        ("1-17-plastiques", "procedes-avances-06", None),
        ("1-18-soudage-ceramique", "procedes-avances-06", "c4"),
    ]:
        support = {"cours": ident, **({"ancre": anchor} if anchor else {})}
        assert support in topics[topic]
        assert courses[ident]["url"] + (f"#{anchor}" if anchor else "") in page("planning.html").links
    # Arbitrage du propriétaire : aucun sujet du planning ne décrit les goujons.
    assert all(s["cours"] != "procedes-avances-04" for supports in topics.values() for s in supports)
    assert topics["1-12-soudage-friction"][0] == {"cours": "procedes-avances-03"}
    subject = next(s for s in data["matieres"] if s["id"] == "corrosion-usure")
    assert subject["module"] == "materiaux"
    materials = re.search(r'<section class="wiki-module" aria-labelledby="module-materiaux">.*?</section>', html("index.html"), re.S).group()
    assert 'href="matieres/corrosion-usure.html"' in materials
