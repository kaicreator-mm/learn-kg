# LM03 independent synthetic trajectory reference (restricted until authorized comparison)

Scope: exact immutable reserved LM02 base, separate reference author, seven actual frozen families/21 tasks/7 rubrics, four deep core paths. No real learner data or empirical claims. This reference is not a learner evaluator, nor an implementation dependency. The author never reads LM04 implementation/results, earlier expected fixtures or actual joint results, and invokes no learner evaluator. Expected slot outcomes, novelty, time groups, state labels and checkpoints are authored before comparison; helpers only assemble explicit declared expectations and statically cross-check against LM01 and frozen record identity.

Files: `cases.jsonl` catalogue, `steps.jsonl` authoritative synthetic step input and expected semantic projection, `not-applicable.jsonl` rubric-specific N/A, `denominator.json` unique steps and per-step hashes/category membership, `static-receipt.json` actual static check counts, `seal.json` exact immutable inputs/reference bytes. `comparison-contract.md` predeclared equality semantics; pure comparison helper and static self-test. `experience.md` records attempts and boundaries, not a scoring input. Use no expected information in the runtime or LM04 developer tests.

From learner-r1, for author/reviewer only:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 reference/verify_seal.py
PYTHONDONTWRITEBYTECODE=1 python3 reference/test_compare_static.py
```
Before comparison, verify seal and exact actual source hashes. No post-comparison regeneration, edit, omission, denominator change or alternative expansion. The deterministic authoring scripts are for independent pre-seal reproduction, not for producing runtime results. The sealed reference has 21 cases, 97 applicable checkpoints, 2 explicit N/A entries (L1 FORM partial in T04 and T10 only), 7 family streams, 4 deep core paths and all 14 categories. The actual joint comparison and actual evaluator are NOT_RUN, independent non-author review still required.
