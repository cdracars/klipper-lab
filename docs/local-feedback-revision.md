# One local revision from checker feedback

This experiment tests a specific route toward local operation: let the same
installed model revise its failed review using locally produced observations.
It is not another blind repetition and does not train the model.

The input contains the original numbered macro excerpt, Qwen's own previous
response, parser-confirmed variable declarations and fresh sandboxed renders.
No Sol response, repair or diagnosis is read by the preparation code or supplied
to the local model. The feedback is informative about the existing defects, so
this measures evidence-assisted correction rather than independent discovery.

The model gets one request, no retry, a 512-token output cap and a 360-second
request deadline. It uses the same installed weight blob, dedicated CPU-only
server and cleanup Job as the earlier run. The plan, prompt, inputs, checker and
runtime are hashed before inference. The local model is asked to retract
contradicted claims and return an entire replacement macro body as JSON.

The checker renders the actual returned `repaired_gcode` string. It does not
substitute a controller-written repair. Both supported material paths must
preserve their declared targets and original print command; missing and
unsupported material must reject. The checks run against the real declarations
and one changed set of declarations to detect hardcoded temperatures. Claims
and retractions require separate review. A passing template does not establish
that every statement in a model's explanation is correct.

`experiments/feedback_revision.py` implements preparation and bounded checking.
It allows a controlled rejection action but refuses loops, template imports,
macros, multiplication, exponentiation and arbitrary calls. Unsupported syntax
is a profile limit, not proof that every rejected template is invalid Klipper.
The verifier emits no G-code to a printer and follows no includes.

Five focused WSL tests exercised the actual installed Jinja renderer. A valid
fixture passes; zeroed or hardcoded targets, omitted rejection, changed print
commands and unsupported template constructs are detected. These bounded
negative controls and declaration perturbations are the chosen property checks.
There is no UI, so Bombadil does not apply. Windows runs the eight existing
ordinary tests and skips these five renderer tests because Jinja is installed
only in the existing WSL environment.

Inference, parser output and renderer execution are local. The hosted Codex
controller prepares and grades this experiment. This is not yet an autonomous
workflow proven to operate with the network disconnected. No extra hosted
reviewer call is part of this round.

## Observed result

The one request completed in about 161 seconds, using 1479 prompt tokens and 233
completion tokens. It stopped normally below the output cap. The model retracted
two false variable-access claims, but also retracted a reproducible branch
finding and confused a declared preset with an assignment in the original
branch. Its literal proposed repair failed template parsing. The controller did
not rewrite the patch. No repair was accepted and no further inference ran.

Parsing failed before branch and changed-declaration checks could run against
this candidate. Those checks remain unrun for this candidate, not additional
observed failures. The owned CPU process tree ended with zero active processes.
Nanite's existing CLI retained and confirmed recall of the transport outcome;
that does not certify the repair.

During this run, Cody clarified that the original config was reportedly a
working copy and a second upload had a reported Z3 error. The uploads are byte
identical. The earlier offline observations are retained, as Cody requested;
their connection to the reported runtime failure is unverified. The exact error
and included alias definitions are still needed. This is not a labeled
known-good versus known-bad pair for training or evaluation.

The private run keeps prompts, outputs, source config and detailed evidence in
ignored local storage. The original configs remain unchanged. This result
supports retaining executable acceptance checks; it does not qualify the local
reviewer or establish that this approach fails on every model or task.

After the frozen run, a negative CLI control exposed that a rejected candidate
still returned process exit zero even though its JSON correctly said
`passed: false`. The checker now returns exit two for rejection and still saves
the failure report. The new integration test failed before this correction and
passed afterward. This administrative correction did not change the model
response, turn the rejected repair into a pass, or trigger another model call.
