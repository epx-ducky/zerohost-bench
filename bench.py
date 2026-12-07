"""Answer quality of a local model behind any OpenAI-compatible server (Ollama, LM Studio, llama.cpp, mlx_lm, vLLM …)
on 92 fixed tasks from three public benchmarks that Artificial Analysis used in its Intelligence Index:

  MMLU-Pro        knowledge, 4 questions per subject = 56
  AIME 2025 I     math, 15 problems with integer answers
  LiveCodeBench   code, 21 problems from Jan–Apr 2025 (7 easy / 7 medium / 7 hard), graded against ALL test cases

Prompts and answer formats follow Artificial Analysis' methodology. The task sample is fixed (seed 0), so runs of
different models and settings compare task by task.

Optional skills, to measure what a small model gains without any training:
  check  (LiveCodeBench) the model runs its program against the PUBLIC examples of the problem statement and gets the
         error back, at most 3 times. Grading still uses all tests, the hidden ones included.
  vote   (MMLU-Pro, AIME) 5 sampled answers, the most frequent final answer counts (self-consistency).

Usage:  python bench.py <label> <base url> --model <name> [--think] [--skill none|check|vote] >> results.jsonl
Prints one JSON line per task. Generated code runs in the macOS sandbox without network and without write access.
"""

from __future__ import annotations

import argparse
import base64
import http.client
import io
import json
import pickle
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

LETTERS = "ABCDEFGHIJ"
SANDBOX = ("(version 1)(allow default)(deny network*)(deny file-write*)"
           "(allow file-write* (subpath \"/private/var/folders\") (subpath \"/dev\"))")
CHECK_ROUNDS = 3
VOTES = 5


def _post(req, tries=60, wait=20):
    """The server may restart in the middle of a run of hours (an update, another job loading a model): wait and
    try again instead of counting every remaining task as wrong in seconds (07.12.2026, 57 tasks lost that way)."""
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=3600) as r:
                return json.loads(r.read())
        except (urllib.error.URLError, ConnectionError, http.client.RemoteDisconnected) as e:
            if isinstance(e, urllib.error.HTTPError) or i == tries - 1:
                raise
            print(f"server not reachable ({e}), retry in {wait} s", file=sys.stderr, flush=True)
            time.sleep(wait)


def ask(a, prompt, temperature):
    messages = prompt if isinstance(prompt, list) else [{"role": "user", "content": prompt}]
    body = {"model": a.model, "messages": messages, "max_tokens": a.max_tokens, "temperature": temperature,
            "chat_template_kwargs": {"enable_thinking": a.think}}
    headers = {"Content-Type": "application/json"}
    if a.api_key:
        headers["Authorization"] = f"Bearer {a.api_key}"
    req = urllib.request.Request(f"{a.base.rstrip('/')}/chat/completions", json.dumps(body).encode(), headers)
    t0 = time.perf_counter()
    d = _post(req)
    text = d["choices"][0]["message"].get("content") or ""
    return text, d.get("usage", {}).get("completion_tokens"), round(time.perf_counter() - t0, 1)


# ── tasks ─────────────────────────────────────────────────────────────────────

def mmlu_pro(data):
    import pandas as pd

    df = pd.read_parquet(data / "mmlu_pro.parquet")
    rng = random.Random(0)
    for cat in sorted(df.category.unique()):
        rows = df[df.category == cat]
        for i in rng.sample(range(len(rows)), 4):
            r = rows.iloc[i]
            opts = "\n".join(f"{LETTERS[j]}) {o}" for j, o in enumerate(r.options))
            prompt = ("Answer the following multiple choice question. The last line of your response should be in "
                      f"the following format: 'Answer: A/B/C/D/E/F/G/H/I/J' (e.g. 'Answer: A').\n\n{r.question}\n\n{opts}")
            yield f"mmlu_pro/{r.question_id}", prompt, r.answer


def aime(data):
    import pandas as pd

    for r in pd.read_parquet(data / "aime2025.parquet").itertuples():
        if r.problem_idx <= 15:  # AIME I
            prompt = (f"Solve the following math problem. Put the final answer, an integer from 0 to 999, in "
                      f"\\boxed{{}}.\n\n{r.problem}")
            yield f"aime2025/{r.problem_idx}", prompt, int(r.answer)


def livecodebench(data):
    rows = [json.loads(line) for line in open(data / "lcb_test6.jsonl")]
    rng = random.Random(0)
    for level in ("easy", "medium", "hard"):
        for r in rng.sample([r for r in rows if r["difficulty"] == level], 7):
            if r["starter_code"]:
                fmt = ("You will use the following starter code to write the solution to the problem and enclose your "
                       f"code within delimiters.\n```python\n{r['starter_code']}\n```")
            else:
                fmt = ("Read the inputs from stdin, solve the problem and write the answer to stdout (do not directly "
                       "test on the sample inputs). Enclose your code within delimiters as follows.\n"
                       "```python\n# YOUR CODE HERE\n```")
            prompt = ("You will be given a question (problem specification) and will generate a correct Python "
                      "program that matches the specification and passes all tests.\n\n"
                      f"Question: {r['question_content']}\n\n{fmt}")
            yield f"livecodebench/{r['question_id']}", prompt, r


# ── grading ───────────────────────────────────────────────────────────────────

def final_answer(bench, text):
    if bench == "aime2025":
        m = re.findall(r"\\boxed\{\s*([0-9]+)\s*\}", text)
        return int(m[-1]) if m else None
    m = re.findall(r"Answer:\s*\**\(?([A-J])\b", text)
    return m[-1] if m else None


class _NoGlobals(pickle.Unpickler):
    def find_class(self, module, name):  # the hidden tests are a pickled string: anything else is refused
        raise pickle.UnpicklingError(f"refused {module}.{name}")


def lcb_tests(r, public_only=False):
    tests = json.loads(r["public_test_cases"])
    if public_only:
        return tests
    raw = r["private_test_cases"]
    try:
        tests += json.loads(raw)
    except json.JSONDecodeError:
        tests += json.loads(_NoGlobals(io.BytesIO(zlib.decompress(base64.b64decode(raw)))).load())
    return tests


_FUNCTIONAL = """
import json, sys
from typing import *
{code}
method = [m for m in dir(Solution) if not m.startswith('_')][0]
args = [json.loads(line) for line in sys.stdin.read().split('\\n') if line.strip()]
print(json.dumps(getattr(Solution(), method)(*args)))
"""


def _code(text):
    blocks = re.findall(r"```(?:python)?\n(.*?)```", text, re.S)
    return blocks[-1] if blocks else None


def first_failure(code, r, tests, sandbox=True):
    """None if every test passes, else a short report of the first failing test."""
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "solution.py"
        src.write_text(_FUNCTIONAL.format(code=code) if r["starter_code"] else code)
        cmd = (["sandbox-exec", "-p", SANDBOX] if sandbox else []) + [sys.executable, "-I", str(src)]
        for t in tests:
            try:
                out = subprocess.run(cmd, input=t["input"], capture_output=True, text=True, timeout=10, cwd=d)
            except subprocess.TimeoutExpired:
                return f"Input:\n{t['input'][:500]}\nTime limit exceeded (10 s)."
            if out.returncode != 0:
                return f"Input:\n{t['input'][:500]}\nError:\n{out.stderr[-800:]}"
            if t["testtype"] == "functional":
                try:
                    same = json.loads(out.stdout) == json.loads(t["output"])
                except json.JSONDecodeError:
                    same = False
            else:
                same = out.stdout.split() == t["output"].split()
            if not same:
                return (f"Input:\n{t['input'][:500]}\nExpected output:\n{t['output'][:500]}\n"
                        f"Your output:\n{out.stdout[:500]}")
    return None


def grade(bench, text, ref, sandbox=True):
    if bench == "livecodebench":
        code = _code(text)
        return code is not None and first_failure(code, ref, lcb_tests(ref), sandbox) is None
    return final_answer(bench, text) == ref


# ── skills ────────────────────────────────────────────────────────────────────

def with_check(a, prompt, r):
    msgs = [{"role": "user", "content": prompt}]
    tokens = secs = 0
    for rnd in range(CHECK_ROUNDS + 1):
        text, t, s = ask(a, msgs, a.temperature)
        tokens, secs = tokens + (t or 0), secs + (s or 0)
        code = _code(text)
        fail = first_failure(code, r, lcb_tests(r, public_only=True), a.sandbox) if code else "No code block found."
        if fail is None or rnd == CHECK_ROUNDS:
            return text, tokens, round(secs, 1), rnd
        msgs += [{"role": "assistant", "content": text},
                 {"role": "user", "content": "I ran your code on the examples from the problem statement. It failed:\n"
                  f"{fail}\n\nFind the bug and give the complete corrected program in one ```python block."}]


def majority(votes):
    """Most frequent non-empty answer; a tie goes to the answer given first."""
    counted = [v for v in votes if v is not None]
    return max(counted, key=counted.count) if counted else None


def with_vote(a, bench, prompt):
    votes, tokens, secs = [], 0, 0
    for _ in range(VOTES):
        text, t, s = ask(a, prompt, a.sampling_temperature)
        tokens, secs = tokens + (t or 0), secs + (s or 0)
        votes.append(final_answer(bench, text))
    winner = majority(votes)
    if winner is None:
        return "", tokens, round(secs, 1), votes
    text = f"\\boxed{{{winner}}}" if bench == "aime2025" else f"Answer: {winner}"
    return text, tokens, round(secs, 1), votes


BENCHES = {"mmlu_pro": mmlu_pro, "aime2025": aime, "livecodebench": livecodebench}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("label", help="name for this run in the output, e.g. qwen3-8b-think")
    ap.add_argument("base", help="OpenAI-compatible base URL, e.g. http://localhost:11434/v1")
    ap.add_argument("--model", default="default_model", help="model name the server expects")
    ap.add_argument("--api-key", default="")
    ap.add_argument("--data", type=Path, default=Path("data"), help="folder from fetch_data.py")
    ap.add_argument("--think", action="store_true", help="ask the chat template for thinking mode")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--only", nargs="*", default=list(BENCHES), choices=list(BENCHES))
    ap.add_argument("--skip", default="", help="earlier output file: tasks in it are not asked again (resume)")
    ap.add_argument("--skill", choices=["none", "check", "vote"], default="none")
    ap.add_argument("--sampling-temperature", type=float, default=0.6, help="for --skill vote")
    ap.add_argument("--no-sandbox", action="store_true",
                    help="run generated code WITHOUT a sandbox (only on a throwaway machine or container)")
    a = ap.parse_args()
    a.sandbox = not a.no_sandbox
    if "livecodebench" in a.only and a.sandbox and not shutil.which("sandbox-exec"):
        sys.exit(f"LiveCodeBench runs model-written code. No sandbox-exec on {platform.system()}: run it in a "
                 "throwaway container with --no-sandbox, or leave it out with --only mmlu_pro aime2025.")
    done = set()
    if a.skip and Path(a.skip).exists():
        done = {(r["label"], r["task"]) for r in map(json.loads, open(a.skip)) if "task" in r}
    for bench in a.only:
        for task, prompt, ref in BENCHES[bench](a.data):
            if (a.label, task) in done:
                continue
            extra = None
            try:
                if a.skill == "check" and bench == "livecodebench":
                    text, tokens, secs, extra = with_check(a, prompt, ref)
                elif a.skill == "vote" and bench != "livecodebench":
                    text, tokens, secs, extra = with_vote(a, bench, prompt)
                else:
                    text, tokens, secs = ask(a, prompt, a.temperature)
                ok = grade(bench, text, ref, a.sandbox)
            except Exception as e:  # one failing request must not end a run of hours
                text, tokens, secs, ok = f"ERROR: {e}", None, None, False
            print(json.dumps({"label": a.label, "benchmark": bench, "task": task, "correct": ok, "tokens": tokens,
                              "seconds": secs, "think": a.think, "temperature": a.temperature,
                              "max_tokens": a.max_tokens, "skill": a.skill, "extra": extra, "tail": text[-300:]},
                             ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
