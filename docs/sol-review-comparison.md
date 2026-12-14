# One hosted Sol comparison

Cody requested one Sol review after the local config-review experiment. A fresh
GPT-6.1 Sol native agent received the same primary prompt and selected excerpt,
without the earlier findings or model output. Its wrapper prohibited tools and
additional context. This was explicitly hosted inference.

On this one case, Sol identified both supported branch defects and made no
unsupported claims about valid macro-variable access. Its described changes
preserved the declared target and the valid material path, then rejected missing
or unsupported material. The controller translated the rejection description
into Klipper expression syntax and verified it through sandboxed template
rendering. Five predicates passed. No G-code, firmware or hardware ran.

The earlier local response partly identified a defect but supplied an unsuitable
repair and two false positives. The observed difference applies to this case.
It is not a general model ranking or a matched speed/cost experiment. Sol's
provider instructions, reasoning and generation settings differed from the local
runtime. Hosted token usage and model-only latency were not measured.

`experiments/verify_sol_review.py` retains the offline verification. The config,
raw responses, numbered excerpt and detailed comparison remain in ignored local
storage. The original input hash still matches. This user-requested one-off had
a prospective fresh-agent launch brief but no separate preregistered plan file.
