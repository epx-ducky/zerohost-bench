# zerohost-bench

How smart is the model on your own computer, really? This script asks a local model 92 fixed tasks from three
public benchmarks and grades the answers. It works with any OpenAI-compatible server: Ollama, LM Studio,
llama.cpp, mlx_lm, vLLM.

| Benchmark | What it tests | Tasks |
|---|---|---|
| [MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) | knowledge, 14 subjects | 56 (4 per subject) |
| [AIME 2025 I](https://huggingface.co/datasets/MathArena/aime_2025) | competition math | 15 |
| [LiveCodeBench](https://huggingface.co/datasets/livecodebench/code_generation_lite) | programming, Jan–Apr 2025 | 21 (7 easy, 7 medium, 7 hard) |

Prompts and answer formats follow the methodology of the Artificial Analysis Intelligence Index. Code is graded
against **all** test cases, the hidden ones included. The sample is fixed, so two runs compare task by task.

Made by [ZeroHost](https://zerohost.de), local AI for offices that must keep their data in the house.

## Quick start

```bash
pip install pandas pyarrow
python fetch_data.py                      # ~140 MB from Hugging Face into ./data, checked by sha256
ollama pull qwen3:8b
python bench.py qwen3-8b http://localhost:11434/v1 --model qwen3:8b --think >> results.jsonl
python score.py results.jsonl
```

A run takes hours on a laptop: thinking models write thousands of tokens per task. If it stops, run the same command
with `--skip results.jsonl` and it continues where it left off.

## Skills: smarter without training

Two optional skills test how much a small model gains from a bit of extra work at answer time:

- `--skill check` (LiveCodeBench): the model runs its program against the **public** examples in the problem
  statement and gets the error back, at most 3 times. Grading still uses all tests.
- `--skill vote` (MMLU-Pro, AIME): 5 sampled answers, the most frequent one counts.

```bash
python bench.py qwen3-8b http://localhost:11434/v1 --model qwen3:8b --think --skill check --only livecodebench >> check.jsonl
python bench.py qwen3-8b http://localhost:11434/v1 --model qwen3:8b --think --skill vote --only mmlu_pro aime2025 >> vote.jsonl
python score.py results.jsonl check.jsonl vote.jsonl
```

## Alltag: everyday tasks (English and German)

Exam questions say little about whether a model helps in an office or at home. `alltag.py` asks 30 everyday tasks
in English or German (same situations and numbers in both), from easy to complex: mails with formal address and word limits, invoice data to JSON, offers with
discount and VAT, timesheets, meeting minutes to tasks, scheduling, redacting personal data, service contracts,
staff rota, utility bills, travel within a budget, power tariffs, moving plans.

Every task has fixed checks (numbers, dates, required facts, formal address, word limits, valid JSON), so no
second AI grades the first. A model answer for each task passes all its checks (`tests/test_alltag.py`). Not measured:
how elegant a text reads.

```bash
python alltag.py qwen3-8b http://localhost:11434/v1 --model qwen3:8b --lang en >> alltag.jsonl
python alltag.py qwen3-8b http://localhost:11434/v1 --model qwen3:8b --lang de >> alltag.jsonl
python alltag.py --auswerten alltag.jsonl      # levels easy/medium/complex (leicht/mittel/komplex), office/home
```

## Safety

LiveCodeBench runs code the model wrote. On macOS it runs in `sandbox-exec` without network and without write access
outside the temp folder. On Linux and Windows there is no such sandbox: run LiveCodeBench only inside a throwaway
container with `--no-sandbox`, or leave it out with `--only mmlu_pro aime2025`.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--model` | `default_model` | model name the server expects |
| `--think` | off | asks the chat template for thinking mode (`enable_thinking`) |
| `--max-tokens` | 8192 | per answer; thinking models may need more on AIME |
| `--temperature` | 0 | for normal runs |
| `--sampling-temperature` | 0.6 | for `--skill vote` |
| `--only` | all three | e.g. `--only aime2025` |
| `--skip FILE` | – | resume: tasks already in FILE are not asked again |

## License

Free for private, non-commercial use under the [PolyForm Noncommercial License 1.0.0](LICENSE.md).
**Companies** that want to use it need a commercial license: write to contact@zerohost.de.

The datasets are not part of this repository; `fetch_data.py` downloads them from their original sources under their
own licenses.
