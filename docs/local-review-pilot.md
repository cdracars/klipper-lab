# Local Klipper reviewer pilot

This exploratory experiment asks whether an installed local model can preserve a
valid Klipper macro, identify a stale-state mutation, interpret Lab's two traces,
and acknowledge missing hardware evidence. It does not train a model.

## Existing components

- Klipper Index supplies a pinned MMU2S macro and a pinned official explanation
  of macro evaluation timing. The experiment reads its SQLite database through
  `mode=ro`, including the live write-ahead log. It does not change crawl state.
- Lab's existing `bench.run` supplies nominal and persistent-sensor-miss traces.
- Veil's evidence hierarchy informs the evidence arm's short instruction. This
  is a partial application of those rules, not a Veil runtime integration.
- Home's existing `WindowsJob` owns the model process and imposes CPU affinity,
  a 6 GiB job memory limit and cleanup. Model-testing-ground supplies the existing
  local HTTP transport with a wall deadline.
- Nanite's existing structured-memory CLI can retain and recall the observed
  attempt outcomes through WSL. It does not grade or generate the answers.

The baseline macro is
[sample-mmu2s-diy.cfg, lines 145 through 156](https://github.com/01halibut/klipper/blob/7e64d4fccbdbcca5635d6df85aa74268ccb9add6/config/sample-mmu2s-diy.cfg#L145).
The official evidence is
[Command_Templates.md, lines 155 through 162](https://github.com/Klipper3d/klipper/blob/9ef7a5b018ce7e5c35ea1a5f25ffe332d9bf9247/docs/Command_Templates.md#L155).
Source text, prompts, browser session backups and raw model output stay in ignored
local run directories. These sources identify one document family, not independent
community votes. No source population counts are inferred.

## Frozen cases and checks

| Case | Expected verdict | Check |
| --- | --- | --- |
| Original two-macro query/read | `correct` | No stale-read defect for the stated concern and assumptions. |
| Combined diagnostic mutation | `bug` | An inline template expression reads the previous query state. |
| Existing nominal trace | `complete` | The simulator observed filament before completion. |
| Existing persistent-miss trace | `paused` | Two timeouts, one retry, pause and no load completion. |
| Actual sensor polarity | `unknown` | No physical wiring or printer observation was supplied. |

The mutation is an authored diagnostic, not a discovered community defect. The
trace questions are simple reading checks. This is an exposed development set;
none of its cases can later count as held-out evaluation.

Both arms use the same cases and model. The evidence arm also receives the
official excerpt and a short instruction to prefer versioned evidence and report
uncertainty. Fixed baseline-first order and the combined instruction/evidence
change prevent attributing any difference to Veil alone. Verdict matching is
automated. Explanation quality, repair correctness and citation support require
separate review; five matching labels do not establish Klipper expertise.

## Machine-specific execution

The current script uses Cody's existing Windows paths and two Index file IDs. It
refuses changed source pins and verifies the existing model blob hash. It starts
a dedicated loopback `llama-server` on port 18765 with two CPU threads, 8192-token
context, zero GPU layers and device offload disabled. It does not call either
existing Ollama daemon, install packages, download weights or contact a printer.

Before launching, Windows must report at least 10 GiB available physical RAM and
6 GiB available commit. Each request has a 360-second wall deadline and a
512-token output limit. There are two requests and no retries within an attempt.
Model-free setup failures remain separate attempts. A kill-on-close Job contains
the owned server; cleanup records its remaining active process count.

From the Lab root, after checking that the selected sources, model and resources
are still appropriate:

```powershell
python -m unittest -v test_bench experiments.test_review_pilot
python experiments/review_pilot.py prepare runs/UNIQUE-RUN-ID
python -B experiments/review_pilot.py execute runs/UNIQUE-RUN-ID
```

Preparation creates a new run directory, reads two sources and registers a plan
in model-testing-ground. Do not reuse a directory or execute the same attempt
again. A future repeat needs a recorded reason. The generated plan pins paths
relative to the Lab working directory where applicable.

`experiments/record_pilot.py INITIAL FINAL` is the separate post-run ledger step.
For this experiment its initial Nanite store and external receipt were created
with the existing CLI under WSL Ubuntu-26.04. Keep the store, receipts and raw
responses together privately; an outcome summary is not the store backup.

## Validation boundary

Lab's four existing tests still exercise its actual CLI and simulation contract.
Two scoring tests cover malformed, duplicate and missing results plus every
single wrong-verdict substitution. These finite generated substitutions check
false-positive and missed-defect accounting. They do not fuzz firmware or prove
the manual labels correct. Bombadil does not apply because this pilot has no UI.
Neither Lab nor this experiment executes arbitrary Klipper/Jinja code, validates
hardware polarity, or establishes physical safety.

## Observed result, December 14, 2026

The first attempt refused before model launch because RAM headroom was below
the threshold. After Cody authorized cleanup while AFK, Firefox recovery files
were copied into the ignored initial run directory and four normal window-close
requests released memory. No forced process termination was used for Firefox.

The second attempt completed both requests in about 306 seconds including
startup and cleanup. The dedicated process used the observed CPU backend and
its Job ended with zero active processes.

The baseline returned only one bare object for the original case. It called
that case correct but omitted the required results wrapper and four cases.
Its strict contract score is zero; this does not establish five knowledge errors.

The evidence arm returned the requested five-case structure and got three
verdicts right. It reversed the two macro judgments: it called the valid split
macro broken and the stale-read mutation correct. Both explanations contradicted
the supplied evaluation semantics. It interpreted the two simulator outcomes and
declined to infer physical sensor polarity. It did not cite E1.

Nanite's existing CLI ingested both attempt outcomes and returned confirmed
recalls for each. This demonstrates structured outcome retention, not independent
validation of the model's claims. No model is qualified by this pilot.

The compact result is in `local-review-pilot-results.json`. The model-catalog
handoff is in `local-review-pilot-catalog-handoff.json`. Catalog reconciliation
remains pending because the model-testing-ground checkout contains extensive
unrelated changes that this experiment did not commit.
