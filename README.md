# prompt-gate

**You improve a prompt. It looks better. What did you just break?**

[![Animated explainer: a new prompt cites more sources, but invents answers, and the gate fails it](docs/video.gif)](docs/video.mp4)

<sub>29-second explainer, no sound. Click it for the Full HD version.</sub>

I wanted my [docs chatbot](https://github.com/omarjesusperezortiz/docs-chat) to cite its sources
more often, so I wrote a better prompt. It worked: citations went from 20 to 28 out of 35.

It also stopped saying "I don't know". Six questions with no answer in the docs now got an invented
one. I would have shipped it. This is the report that stopped me:

> ### Prompt gate: FAIL ❌
>
> - `refusals` fell 29 points (the limit is 5)
>
> | Check | Before | After | Broken | Fixed | |
> |---|---|---|---|---|---|
> | Contains the expected facts | 34/35 | 33/35 | 1 | 0 | could be luck |
> | Cites a source that exists | 20/35 | 28/35 | 1 | 9 | unlikely to be luck |
> | Says "I don't know" when the sources have no answer | 17/21 | 11/21 | 6 | 0 | unlikely to be luck |

prompt-gate runs the same questions with the old and the new version, compares them **case by
case**, and fails the pull request when quality drops. No dependencies, no API key: about 300 lines
of Python and a local model.

## Five real experiments

56 questions about the HTTPX docs, 35 with an answer and 21 without. Llama 3.2 3B, on an Apple M4.

| Change | Facts (of 35) | Citations (of 35) | Refusals (of 21) | Gate |
|---|---|---|---|---|
| Baseline | 34 | 20 | 17 | |
| Nothing changed, run again | 34 | 20 | 17 | PASS |
| [Shorter prompt](experiments/shorter.txt), without the rules | 34 | 9 | **0** | FAIL |
| [Asks for citations first](experiments/cite-first.txt) | 33 | **28** | 11 | FAIL |
| [Second try](experiments/refuse-first.txt), refusal rule first | 35 | 26 | 14 | FAIL |
| Smaller model, Llama 3.2 1B | 29 | 27 | 3 | FAIL |

- Running the same version twice changed nothing, so a difference comes from the change and not from
  noise. That was measured on one machine; other hardware can answer differently.
- Neither of my two "better" prompts passed. The chatbot still uses the original one.
- Every answer is in [`experiments/results`](experiments/results).

## How it decides

```mermaid
flowchart TD
    PR[Pull request changes a prompt or the model] --> OLD[Old version answers]
    PR --> NEW[New version answers]
    OLD --> G[Grade every answer<br/>facts, citations, refusals]
    NEW --> G
    G --> C{"Did a score fall more than the limit,<br/>or did a critical case break?"}
    C -- yes --> F[FAIL: the check turns red<br/>and the comment shows the broken cases]
    C -- no --> P[PASS]
```

- **Case by case.** Two versions can have the same score and break different things. The report lists
  every case that worked before and fails now, with both answers.
- **Critical cases.** Some questions may never break, whatever the average says.
- **Luck.** The last column says if a difference this uneven could be chance (a sign test). It
  informs and does not decide: with few cases, a real problem can also look like luck.

[docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) follows one change through the code.

## Run it

You need [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com) with
`ollama pull llama3.2:3b` (2 GB).

```bash
uv sync
uv run prompt-gate run --out out/before.json
# edit prompts/answer.txt
uv run prompt-gate run --out out/after.json
uv run prompt-gate compare out/before.json out/after.json   # exit code 1 means FAIL
```

A run takes about 2 or 3 minutes on an Apple M4. To see a FAIL without running a model:

```bash
uv run prompt-gate compare experiments/results/baseline.json experiments/results/shorter.json
```

**Your own project:** put your questions in a JSON file like [`cases/httpx.json`](cases/httpx.json)
and set the limits in [`gate.toml`](gate.toml).

## In GitHub Actions

[`prompt-gate.yml`](.github/workflows/prompt-gate.yml) runs on pull requests that touch the prompt, the
model or the cases. It answers with both versions on the same machine, comments the report and turns
red on FAIL. It uses 21 of the 56 cases, because GitHub's machines have no GPU.

**See it fail for real:** [this pull request](https://github.com/omarjesusperezortiz/prompt-gate/pull/1)
tries the shorter prompt. Refusals fell from 7 of 7 to 0 of 7, and the gate turned red. That run took 24
minutes without a GPU, which is the price of using a free local model in CI.

## Limits

- **It only sees what you ask.** The facts check looks for words. One answer in the second try says
  HTTPX follows redirects by default, which is false, and it still passed.
- **I got one case wrong.** "Can I log every outgoing request?" expected an answer that its sources do not
  have, so invented answers passed. I fixed the case and graded the saved answers again. No verdict
  changed. A test now checks that every expected fact is in the sources.
- **56 cases is small.** One case moves a score by 3 to 5 points.
- **The sources are frozen.** Each case includes the text the search found, so this tests the prompt
  and the model, not the search.

The documentation text inside the cases comes from [HTTPX](https://github.com/encode/httpx) and keeps
its [BSD licence](cases/HTTPX_LICENSE.txt).
