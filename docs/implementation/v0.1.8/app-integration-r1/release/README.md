# Learn-KG 0.1.8 R2 — scoped internal SDK delivery

**Scoped internal delivery:** AP02 P1 accepted and AP02/AP04 merged exactly; AP05 conditional acceptance is consumed only after the exact final gate and merged tree readback recorded in #237 and #230. Corrected wheel SHA256 `2623c68beec3a81ac3fed33d331fa912037f7ea07e054504631a535ff10d7bf6` (16950 bytes) supersedes the earlier wheel; actual corrected installation, Quickstart and separate-process recovery are recorded in `sdk/p1-lifecycle-receipt.json`. This is the local, platform-neutral SDK, not a native app or public service. HSK 1 listening (two distinct engineering roles in ADOPTED only), HSK 3 reading and HSK 2 keyboard SUPPORT; 32 catalog rows, 3 executable records in ADOPTED, 29 HOLD. No general HSK coverage, real learner assessment, speech scoring, human hearing or production qualification.

## Restore and install

Use the separate clean frozen Git checkout `7f0ca97937d6d1a3b25131bd6af47a5a13772715` (tree `6447c5c2a8a2a933f4c106c49c0407b25f2daed5`). Restore from verified historical Git objects plus the already pinned archive and WAV assets, as documented in `validation/actual/README-experience.md`. Verify `intake/source/source-pins-r2.json`: 40 release files, 65 package files, 48 external inputs, archive and 3 WAV. Do not move source paths into a wire command. The wheel contains code only, not the predecessor or its media.

From this version's implementation root, use a dedicated Python environment with jsonschema 4.19.2 and setuptools 78.1.1 (tested); choose new paths outside both checkouts:

```sh
python3 sdk/stage_package.py /tmp/learn-kg-stage-new
SOURCE_DATE_EPOCH=1704067200 python3 -m pip wheel --no-index --no-build-isolation --no-deps --wheel-dir /tmp/learn-kg-wheel-new /tmp/learn-kg-stage-new
python3 -m pip install --no-index --no-deps /tmp/learn-kg-wheel-new/learn_kg_consumer-0.1.8-py3-none-any.whl
```

The offline command assumes verified dependencies already installed. For a normal environment, install pinned dependencies first. The fixed epoch is a reproducibility convention, not an actual creation date. Expected wheel SHA256 in manifest. Default wheel creation timestamps are not deterministic.

## Run a real reference workflow

```sh
python3 /path/to/version-root/release/quickstart.py --repo /path/to/frozen-predecessor --restored /path/to/restored --catalog /path/to/version-root/intake/source/catalog-r2.json --progress /tmp/learn-kg-progress-new.json
```

The script is a synthetic demonstration of the public SDK API and Skill sequence (open, query, present, verify/install/ACK, observe, feedback, close), not a scored learner trial. Interpret actual returned HOLD/UNKNOWN/CLARIFY; do not invent a next step. It logs bounded feedback, no answers or stimulus. For an independent Node consumer, use the AP03 `Consumer` and `Progress` in `examples/reference_consumer.mjs` with AP02 `commandClient` from `bridge/command_client.mjs`, **not** the old AP03 fixed-20s fixture HTTP helper. Lifecycle calls use 135s, interactive calls 20s. The local server comes from installed `build_server(sdk.command)` and a per-run opaque capability. See actual external Node scenario and local test launcher under `validation/actual/` and `tests/bridge/`; no public bind, no npm/Android.

Skill: `skills/learn-kg-consumer/SKILL.md` plus this current import/transport handoff. Original AP03 quickstart describes development preparation; this is the AP05 overlay with actual module names. After STOP, CLOSE; after interruption stop/drain the prior session, mark interrupted and create a fresh session. Never replay ACK. Store only the minimal scratch progress identity/status.

## Delivery boundaries and evidence

The historical candidate ledger is retained; `release/cumulative-final.json` binds A01–18 formal acceptances, A19 conditional acceptance and the A20 deterministic final gate. Final AP05 disposition is the immutable merged-tree receipt on #237 and #230; the in-tree ledger intentionally does not assert its own post-merge success. The manifest pins every version-root blob except itself and the corrected deterministic wheel. Internal delivery only, not public release authorization. No extra account or permission requirement. No CI PASS is asserted. Existing three WAV reused; Gemini only if an actual gap is found.
