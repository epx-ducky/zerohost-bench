import json
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import alltag  # noqa: E402

IDS = [t["id"] for t in alltag.TASKS]
BOTH = alltag.aufgaben("de") + alltag.aufgaben("en")
BOTH_IDS = [f"{t['sprache']}-{t['id']}" for t in BOTH]


def test_thirty_unique_tasks_spread_over_levels():
    assert len(IDS) == 30 and len(set(IDS)) == 30
    assert Counter(t["stufe"] for t in alltag.TASKS) == {"leicht": 10, "mittel": 11, "komplex": 9}


@pytest.mark.parametrize("task", BOTH, ids=BOTH_IDS)
def test_model_answer_passes_every_check(task):
    punkte, fehlt = alltag.bewerten(task, task["muster"])
    assert punkte == 1.0, fehlt


@pytest.mark.parametrize("task", BOTH, ids=BOTH_IDS)
def test_empty_answer_fails(task):
    assert alltag.bewerten(task, "")[0] < 1.0


def test_numbers_in_german_and_english_notation():
    assert alltag.zahl("2.627,52 €") == 2627.52
    assert alltag.zahl("2627.52") == 2627.52
    assert alltag.zahl("1.405") == 1405
    assert alltag.zahl("−3,0") == -3.0
    assert alltag.zahl("35.5") == 35.5
    assert alltag.zahl("keine") is None


def test_wrong_answers_are_caught():
    t = {x["id"]: x for x in alltag.TASKS}
    assert alltag.bewerten(t["rabatt-brutto"], "Ergebnis: 2.628,00")[0] == 0
    assert alltag.bewerten(t["termin-absage"], t["termin-absage"]["muster"].replace("Ihnen", "dir"))[0] < 1
    bad_plan = json.loads(t["dienstplan"]["muster"])
    bad_plan["Sa"]["spaet"] = "Anna"                     # Anna never on Saturday
    assert not alltag.dienstplan(json.dumps(bad_plan))
    assert alltag.bewerten(t["lager-bestellungen"], t["lager-bestellungen"]["muster"].replace('"K5"]', '"K4"]'))[0] < 1


def test_thinking_is_ignored():
    t = next(x for x in alltag.TASKS if x["id"] == "haushaltsbudget")
    assert alltag.bewerten(t, "<think>Ergebnis: 1</think>Ergebnis: 917 €")[0] == 1.0


def test_report(tmp_path, capsys):
    f = tmp_path / "r.jsonl"
    f.write_text("\n".join(json.dumps({"label": "m", "task": i, "stufe": s, "bereich": "privat", "punkte": p,
                                       "bestanden": p == 1}) for i, s, p in
                           [("a", "leicht", 1), ("b", "komplex", 0.5)]))
    alltag.auswerten([f])
    out = capsys.readouterr().out
    assert "1/1" in out and "0/1" in out and "75%" in out and "m [de]" in out


def test_list_items_may_carry_extra_words():
    t = next(x for x in alltag.TASKS if x["id"] == "mahnliste")
    good = '{"mahnen": ["R-105 Praxis Dr. Lang", "R-101 Müller GmbH", "R-103 Kanzlei Weber"], "summe": "4.130,00 €"}'
    assert alltag.bewerten(t, good)[0] == 1.0
    assert alltag.bewerten(t, good.replace('"R-103 Kanzlei Weber"', '"R-102 Bäckerei Ott"'))[0] < 1.0


def test_english_has_every_task_and_the_same_shape():
    from alltag_en import EN
    assert set(EN) == set(IDS)
    for t in alltag.aufgaben("en"):
        assert t["prompt"] != next(x for x in alltag.TASKS if x["id"] == t["id"])["prompt"]
        assert t["stufe"] and t["bereich"]


def test_english_numbers():
    assert alltag.zahl("2,627.52", en=True) == 2627.52
    assert alltag.zahl("1,405", en=True) == 1405
    assert alltag.zahl("1,405") == 1.405          # German: comma is the decimal sign
    en = {t["id"]: t for t in alltag.aufgaben("en")}
    assert alltag.bewerten(en["rabatt-brutto"], "Result: €2,627.52")[0] == 1.0
    assert alltag.bewerten(en["haushaltsbudget"], "Result: 1,105")[0] == 0
    de = {t["id"]: t for t in alltag.aufgaben("de")}
    assert alltag.bewerten(de["haushaltsbudget"], "**Ergebnis:** € 917")[0] == 1.0
