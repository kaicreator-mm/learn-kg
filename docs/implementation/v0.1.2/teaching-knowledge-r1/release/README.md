# Learn-KG 0.1.2 R2 internal delivery candidate
This directory is the TK07 candidate package, not a tag or release authority. Independent cumulative review must accept the exact candidate before the controller freezes. Prior R1 and builder receipts remain historical, including their then-pending gates. The actual external #143/7670571318 independently accepts the R2 internal core. No actual human sessions required; actual live preflight stays HOLD, actual spoken skill and learner effect NOT_TESTED, rights HOLD.
## Recovery and actual consumption
Check out the candidate exact Git commit with all historical pinned Git objects (not shallow export). Python 3 + jsonschema + FFmpeg; read candidate-manifest-r2.json for authorized archive and audio identities, hashes and ten auxiliary objects. Verify all listed input file hashes and exact package tree before execution. From repository root:
```sh
ROOT=docs/implementation/v0.1.2/teaching-knowledge-r1
AUX=$(mktemp -d)
python "$ROOT/consumer/internal_delivery.py" --package "$ROOT" prepare-aux --checkout . --output "$AUX"
python "$ROOT/release/verify_restore.py" /path/to/b049.zip "$ROOT" "$AUX" /path/to/authorized-lesson10.mp3 /path/to/restore-receipt.json
python "$ROOT/consumer/internal_delivery.py" --package "$ROOT" internal-coverage --archive /path/to/b049.zip --aux-root "$AUX" --audio /path/to/authorized-lesson10.mp3
rm -rf "$AUX"
```
The current scoped projection reproduces the accepted builder coverage bytes, which intentionally remain HOLD_PENDING_EXACT_INDEPENDENT_ACCEPTANCE as generated; read exact acceptance #143/7670571318 separately. Do not rewrite historical receipts. Library runtime supports teaching/explain/preflight/relation/canonical as described in consumer/README.md. Use one open context for multiple queries; SQLite is in memory only. The R2 entrypoint is internal_delivery.py; older G1/G2 README/statuses and live-session protocol remain historical, not current release requirements.
## Evidence boundary and handoff
48 HSK cells +8 general rows fixed: six scoped material/program DEMONSTRATED,36 PARTIAL,5 HOLD missing audio,1 SOURCE_GAP L1 writing, eight general PARTIAL. Two synthetic design paths are separate, not additional DEMONSTRATED. Actual audio is mandatory for six scoped approvals; without it the internal gate HOLD. 12 actual speaking/communication live preflights remain HOLD. H01–H05 remain open in residual-handoff-r2.json. 0.1.3 curriculum/tasks/assessment inherits stable typed refs and conditions, distinct support and independent examples, source evidence and material/refusal boundaries. No official score, full professional, learner mastery, real speech, public or training qualification. No original media is bundled; no public release. No new CI claimed. Independent reviewer should restore exact candidate, check representative journeys and candidate/accepted scope and immutable preservation; no full historical matrix repetition.
