# Review a privately supplied config

The December 14 follow-up used a user-supplied config as a real project case.
The config, excerpts, model output, renderer results and findings stay in ignored
local storage. They are not published with this source.

`experiments/attachment_case.py` prepares a single focused macro review. It
records the original file hash and selected line range, keeps the model blind to
controller findings and registers a distinct plan. The existing pilot executor
then runs one request in the same bounded CPU-only process. An empty acceptance
map means an open-ended response, not an automatic correctness score.

`experiments/check_attachment.py` uses the installed WSL Jinja package for a
sandboxed render of the manually reviewed macro. It uses the parser settings and
template delimiters found in pinned Klipper source from Index. It follows no
includes and executes no emitted G-code. These checks are narrower than firmware
startup or a hardware test. The supplied config's actual firmware version was
not established.

The focused review completed locally. The model noticed part of a real branch
defect but also made unsupported claims about valid macro-variable access and
proposed a repair that did not preserve the declared target. Offline parser and
renderer checks distinguished those claims. This is development evidence for
requiring verification, not a model qualification.

The actual checks covered two supported material paths and an unsupported path,
plus one scratch-only correction. They did not fuzz arbitrary templates. There
was no interactive UI, so Bombadil did not apply. Seven ordinary Lab and scoring
tests passed at this checkpoint. Parser and renderer predicates against the
supplied file intentionally reported unresolved conditions; those are findings,
not a claim that the whole config passed.

After this frozen run, the scoring helper was checked against a custom case set
and adjusted so malformed open-ended responses cannot receive a misleading
five-case correctness score. Eight ordinary tests pass at the final source
checkpoint. The completed inference was not rerun for this reporting change.

Nanite's structured-memory CLI retained and recalled the attempt outcome through
WSL. The original file hash still matched afterward. The local model's owned
process tree ended with zero active processes. Full firmware validation requires
the included files and actual version; no printer settings were changed.

The aggregate catalog handoff is `user-config-review-catalog-handoff.json`.
Reconciliation into model-testing-ground remains pending alongside the initial
pilot handoff. Detailed private evidence remains at its original local paths.
