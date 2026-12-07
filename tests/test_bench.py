import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bench  # noqa: E402
import score  # noqa: E402


def test_final_answer_takes_the_last_one():
    assert bench.final_answer("mmlu_pro", "Answer: B … no wait\nAnswer: **D**") == "D"
    assert bench.final_answer("aime2025", "\\boxed{12} hmm, actually \\boxed{ 70 }") == 70
    assert bench.final_answer("aime2025", "no box") is None


def test_majority_ignores_missing_and_breaks_ties_by_first():
    assert bench.majority([None, "C", "A", "C"]) == "C"
    assert bench.majority(["B", "A", "A", "B"]) == "B"
    assert bench.majority([None, None]) is None


def _problem(starter=""):
    return {"starter_code": starter, "public_test_cases": json.dumps(
        [{"input": "2 3\n", "output": "5\n", "testtype": "stdin"}]), "private_test_cases": "[]"}


@pytest.mark.skipif(not shutil.which("sandbox-exec"), reason="macOS sandbox")
def test_code_is_graded_in_the_sandbox():
    good = "```python\na, b = map(int, input().split())\nprint(a + b)\n```"
    bad = "```python\nprint(0)\n```"
    assert bench.grade("livecodebench", good, _problem())
    assert not bench.grade("livecodebench", bad, _problem())
    assert "Expected output" in bench.first_failure("print(0)", _problem(), bench.lcb_tests(_problem()))


@pytest.mark.skipif(not shutil.which("sandbox-exec"), reason="macOS sandbox")
def test_sandbox_blocks_writes_outside_temp():
    target = Path.home() / ".zerohost_bench_sandbox_probe"   # pytest's tmp_path is inside the allowed temp folder
    code = f"open({str(target)!r}, 'w').write('1')\nprint(5)"
    try:
        assert bench.first_failure(code, _problem(), bench.lcb_tests(_problem())) is not None
        assert not target.exists()
    finally:
        target.unlink(missing_ok=True)


def test_score_counts_per_run_and_benchmark():
    lines = [json.dumps({"label": "m", "skill": "none", "benchmark": "aime2025", "correct": c}) for c in (1, 0, 1)]
    lines.append(json.dumps({"label": "m", "skill": "vote", "benchmark": "aime2025", "correct": True}))
    runs = score.score(lines + ["not json"])
    assert runs[("m", "none")]["aime2025"] == [2, 3]
    assert runs[("m", "vote")]["aime2025"] == [1, 1]


def test_post_retries_then_gives_up(monkeypatch):
    import urllib.error
    import urllib.request
    calls = []

    def down(*a, **k):
        calls.append(1)
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", down)
    monkeypatch.setattr(bench.time, "sleep", lambda s: None)
    with pytest.raises(urllib.error.URLError):
        bench._post(urllib.request.Request("http://127.0.0.1:9/x"), tries=3, wait=0)
    assert len(calls) == 3
