# How it works

Follow one change: you edit `prompts/answer.txt` and open a pull request.

## 1. The cases (`cases/httpx.json`)

Each case has a question, the sources the chatbot's search found for it, and what a good answer must
contain. `answerable: false` means the only good answer is "I don't know".

The sources are frozen on purpose. If the search also ran each time, a bad result could come from the
search or from the prompt, and you would not know which.

## 2. Answer (`run.py`)

`run_cases` sends every question to the model and saves the graded answers in a JSON file. The model is
just a function that gets two strings and returns one. Tests pass a fake function, so they need no
model. It is the same idea as dependency injection in NestJS or Spring.

The settings remove randomness (`temperature: 0` and a fixed seed). I checked it: the same version, run
twice, gave the same grades in all 56 cases.

## 3. Grade (`checks.py`)

Plain code, no second AI as a judge. Tools such as DeepEval or Ragas often use a model to grade, which
can understand more, but that grade can change between runs and costs another call. For "does it cite?"
or "does it refuse?", code is enough and always gives the same result.

The three checks are kept apart. One combined score would have hidden the problem: my prompt gained 9
citations and lost 6 refusals, which looks like progress if you add them up.

## 4. Compare (`compare.py`)

For each check, every case is in one of four groups:

| | Passes now | Fails now |
|---|---|---|
| **Passed before** | same | **broken** |
| **Failed before** | fixed | same |

The gate fails if a score falls more than its limit in `gate.toml`, or if a critical case is broken.

It refuses to compare two runs made with different cases. `fingerprint` is a hash of the cases, so
editing a question changes it.

**The luck column.** If a change did nothing, a case that flips is as likely to break as to be fixed,
like a coin. 6 broken and 0 fixed is 6 heads in a row: about a 3% chance, counting both sides. Under 5%
the report says "unlikely to be luck".

## 5. Report (`report.py`) and exit code (`cli.py`)

The report is markdown. `compare` returns exit code 1 on FAIL, and that is all a CI system needs to turn
a check red.

## 6. The workflow

- Both versions run on the same machine, because the same model can answer differently on other
  hardware.
- The old prompt and model come from the base branch with `git show`. The code and the cases come from
  the pull request, so both versions answer the same questions.
- It uses `pull_request`, not `pull_request_target`: code from a stranger's fork never gets write access.

## Questions to expect in an interview

- **Why not only look at the average?** Two versions can score the same and break different cases. The
  broken ones are what you need to read.
- **Why a limit instead of "no case may break"?** With a strict rule almost every change fails and people
  start to ignore the gate. Critical cases have the strict rule, the rest have a limit.
- **Can a bad change pass?** Yes. If no case covers the problem, or if the word check is fooled. When that
  happens, the fix is to add a case.
- **What would you change for a bigger team?** Save every run to see trends, and add cases from real
  questions that readers voted down.
- **What if the model is random?** Run each case several times and compare pass rates, not single answers.
