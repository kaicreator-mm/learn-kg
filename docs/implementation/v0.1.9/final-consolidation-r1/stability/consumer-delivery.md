# Learn-KG 0.1.9 R1 — consumer delivery candidate

Status: engineering candidate; formal R1 design and cumulative acceptance pending. This guide consolidates the actual remote-origin recovery and installed consumer witnesses. It does not introduce another SDK, native app, qualification gate or new source data. Use the existing 0.1.8 SDK until there is an actual code change requiring a new version.

## What the consumer can use

| Record | Engineering route | Limits |
| --- | --- | --- |
| MM02.LISTENING.L1 | ADOPTED, separate SUPPORT and INDEPENDENT transport assets | baseline/ROLLBACK HOLD; independent transport role does not confer independent assessment credit |
| MM02.READING.L3 | TEXT, SUPPORT | exact prior engineering support |
| MM02.WRITING.L2 | KEYBOARD, SUPPORT | controlled writing, not handwriting or open-writing scoring |

The frozen catalog has 32 design records, 3 executable and 29 HOLD, and 24 media assets (3 scoped, 21 HOLD). The third scoped media asset is not another adopted listening route. These are not counts of all HSK knowledge. Real learner effect, speech scoring, human hearing, official qualification, production/public distribution remain unestablished. Use the exact catalog and query the runtime, not a copied table as a routing authority. H01–H05 and all historical gaps are retained by original identity in ../intake/cross-version-index.json.

## Reproduce inputs from remote origins

Existing user-authorized GitHub and Drive access is sufficient. No additional account or permission approval. Use a development machine with Python, Git and the existing rclone Drive remote. In the actual recovery, Git fetch and small temporary transfer ran on the jump host; extraction, catalog reconstruction and SDK execution ran on the home CPU. Do not run heavy jobs on the jump host. The combined shell recipe below is assembled from verified component commands; the exact combined recipe has not itself been run as a single command.

Use a fresh scratch directory and the 13 exact commits in ../intake/durable-source-preflight.json (the additional delivery ref supplies the SDK and guide, not another input pin). Git must use the existing configured credential helper; do not paste tokens or place secrets in the checkout.

```sh
set -eu
umask 077
w=$(mktemp -d /tmp/lk-delivery-XXXXXX)
remote=https://github.com/kaicreator-mm/learn-kg.git
delivery=3630207601451be3a6618290144e73a38daabb3d
prior=7f0ca97937d6d1a3b25131bd6af47a5a13772715
git init --bare -q "$w/pins.git"
for c in \
  1ee30eab973e7dc5facdee80e2fa2332395322ce \
  6d2085823fea51a4a9059f2de2f4980d2e86f5b4 \
  a1a3f3f682400dd513b035ef7eddc98ec0f705cd \
  b0b7b7e4ad36bddcf9ecbdf485513c7969b4ecf7 \
  b86551b819ed9439c9a81090f526e1c54dcd9059 \
  be4f08e73a3eecbca3db63d853e13736af2d4afd \
  e64114e5584e125bb623ac486be9bd40a68972c0 \
  c88b85a4c5a76b685eac800e4ede926bb72e1e2b \
  "$prior" \
  cfe9571e72695c6af4e74c8346ae22a1c1d311f7 \
  9baf4ce777849f7b85df55f99f721f376eda8d2c \
  a15ba99f2c2292c825b5cf97c841ac444bc9a7d9 \
  f1e13c0345621a301ed8e080ce6577a62f262983
do
  git --git-dir="$w/pins.git" fetch --no-tags --depth=1 "$remote" "$c:refs/learn-kg/pins/$c"
  test "$(git --git-dir="$w/pins.git" rev-parse "refs/learn-kg/pins/$c")" = "$c"
done
test "$(git --git-dir="$w/pins.git" for-each-ref refs/learn-kg/pins | wc -l)" -eq 13
git --git-dir="$w/pins.git" fetch --no-tags --depth=1 "$remote" "$delivery:refs/learn-kg/delivery/$delivery"
git --git-dir="$w/pins.git" worktree add --detach "$w/repo" "$prior"
git --git-dir="$w/pins.git" worktree add --detach "$w/delivery" "$delivery"
v="$w/delivery/docs/implementation/v0.1.8/app-integration-r1"
mkdir "$w/media"
rclone copyto "gdrive:learn-kg/Source-Index/v0.1.1/learn-kg-v011-r5-b049-closeout-internal.zip" "$w/archive.zip"
echo "2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d  $w/archive.zip" | sha256sum -c -
while read -r rel hash; do
  rclone copyto "gdrive:learn-kg/Audio/production-r1/$rel" "$w/media/$hash.wav"
  echo "$hash  $w/media/$hash.wav" | sha256sum -c -
done <<'MEDIA'
G01/audio/LKGA-0001.wav 2300339150c3b86ee24c989ba5353ac29e6b8b2f83f70cb54b5b611398d777ff
G01/audio/LKGA-0002.wav 2ce76aa3d0da5c695eee3e012c9e6817aac886ce654269661bfe5ed695d2078d
G03/audio/LKGA-0011.wav 2214d88619f39387d0790a75f993a82efbb37421449b6ac3aef40b992d7be36f
MEDIA
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 "$w/repo/docs/implementation/v0.1.6/multimodal-r1/release/restore_joint_inputs.py" --git-source "$w/repo" --archive "$w/archive.zip" --media-source "$w/media" --output "$w/restored"
python3 "$v/intake/source/build_catalog.py" --repo "$w/repo" --restored "$w/restored" --output "$w/rebuilt"
cmp "$v/intake/source/catalog-r2.json" "$w/rebuilt/catalog-r2.json"
cmp "$v/intake/source/source-pins-r2.json" "$w/rebuilt/source-pins-r2.json"
test -z "$(git -C "$w/repo" status --porcelain)"
test -z "$(git -C "$w/delivery" status --porcelain)"
```

Expected restore counts: 65 package, 48 external, archive and 3 WAV. Expected catalog SHA256 339ffc5584f21872962e95deb9c5eceb9988f4573928974d3540a9b95f75b5d2 and source-pins SHA256 978f89208cb30e50581db903a88c7ae767733bd3d1b93a798f4f6ac5fe626244. If an exact original input is missing or fails hash validation, stop that route and diagnose; do not regenerate substitute bytes with Gemini. A new synthetic audio candidate is only for a separate concrete gap, with distinct provenance and validation. None was found for this scoped delivery.

## Build, install, and run

Continue in a dedicated Python environment with tested jsonschema 4.19.2 and setuptools 78.1.1 already installed, as required by the original release README. The wheel build is offline; no source edits or copied knowledge bundled into it. The deterministic wheel can also be reused after hash verification. Run the actual quickstart from the installed module (not the SDK source tree); include the full version root so the reference example is present.

```sh
python3 "$v/sdk/stage_package.py" "$w/stage"
SOURCE_DATE_EPOCH=1704067200 python3 -m pip wheel --no-index --no-build-isolation --no-deps --wheel-dir "$w/wheel" "$w/stage"
wheel="$w/wheel/learn_kg_consumer-0.1.8-py3-none-any.whl"
echo "2623c68beec3a81ac3fed33d331fa912037f7ea07e054504631a535ff10d7bf6  $wheel" | sha256sum -c -
python3 -m pip install --no-index --no-deps --target "$w/installed" "$wheel"
export PYTHONPATH="$w/installed"
cd "$w"
python3 "$v/release/quickstart.py" --repo "$w/repo" --restored "$w/restored" --catalog "$w/rebuilt/catalog-r2.json" --progress "$w/progress.json"
```

Expected A19_QUICKSTART_PASS, catalog 32, executable 3, evaluation HOLD, outcome UNKNOWN, projection PROJECTED, decision CLARIFY, 19 connections closed, zero canonical mutations and no persistent SQLite. This is a synthetic engineering demonstration, not learner scoring. After a failure, preserve the receipt and use fresh scratch progress for retry.

## Integrate the SDK

Start from the original Python and Node reference clients under examples/ in the pinned delivery root. Use the configured SDK with the exact restored inputs and catalog, and the validated command client; the Python quickstart above demonstrates the public API. Node uses bridge/command_client.mjs with examples/reference_consumer.mjs and the installed local server in tests/bridge/actual_server.py. Follow release/README.md and skills/learn-kg-consumer/SKILL.md in the exact delivery checkout. The local server is loopback-only, not a public service.

Lifecycle: OPEN → QUERY → PRESENT → verified delivery / ACK → OBSERVE → feedback → CLOSE. STOP drains before CLOSE. After interrupted unacknowledged delivery, close the old session and open a fresh session, never replay an old ACK or pending exposure. ROLLBACK restores the prior eligible reading/writing routes and places the audio route in HOLD. Persist only the reference client's minimal session/request/record/status fields, not stimulus or answers. Use the actual returned state rather than extrapolating a score.

## Evidence and operational lessons

- Remote-origin input recovery: ../intake/remote-origin-recovery.json; actual fresh Drive bytes and all 13 Git refs, EXIT0, byte-identical regenerated catalog/pins. The home physical host was the same; no independent-host runtime claim.
- Installed runtime: installed-sdk-witness.json; first installation worked but quickstart failed because a reference example was missing (EXIT1). Exact example transfer corrected it; subsequent reading, listening, rollback and actual separate-process recovery succeeded (EXIT0). No repeat execution needed for this documentation step.
- Existing 0.1.8 deterministic wheel build and runtime: #237/7773240474, #230/7773242481. No version relabeling or new runtime claim.
- Current guide drafted from original exact source and terminal receipts, includes dependency closure, failure guidance, fresh scratch and precise HOLD scope. This documentation is not a new formal FC01 acceptance.
