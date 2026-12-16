# Durable source recovery (actual candidate preflight)

Status: FC00/FC01 evidence preparation only; design PR245 not yet accepted. Source identities and eligibility remain unchanged. Durable cache on home CPU: `$HOME/.local/share/learn-kg/source-cache`, not on jump host, not a temporary task directory. Original Drive IDs and full SHA-256 pins, local filenames and 13 exact Git commit refs are in `durable-source-preflight.json`. The archive Drive SHA-256 and size match. The three Drive WAV metadata records confirm names/sizes and existence; their SHA-256 was verified on the local cached copies, not a fresh cloud download. No shared/public permission changes. Wheel rebuild from exact 0.1.8 source remains canonical; retained byte-verified wheel is a convenience, not a new version or public distribution. The durable cache is local persistence, not a guarantee against host/disk loss.

## Repeatable restore

Use a clean existing 0.1.8 delivery checkout or retrieve its exact `intake/source/{build_catalog.py,catalog-r2.json,source-pins-r2.json}` from commit 3630207601451be3a6618290144e73a38daabb3d. Set `delivery` to the directory containing those three files. Run on home CPU in a fresh directory. The following commands mirror the successful component attempts; they are a combined recipe, not a separately executed script receipt.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
base="$HOME/.local/share/learn-kg/source-cache"
w=$(mktemp -d /tmp/lk-v019-restore-XXXXXX)
git --git-dir="$base/git-pins.git" worktree add --detach "$w/repo" 7f0ca97937d6d1a3b25131bd6af47a5a13772715
mkdir "$w/media"
for h in 2214d88619f39387d0790a75f993a82efbb37421449b6ac3aef40b992d7be36f 2300339150c3b86ee24c989ba5353ac29e6b8b2f83f70cb54b5b611398d777ff 2ce76aa3d0da5c695eee3e012c9e6817aac886ce654269661bfe5ed695d2078d; do
  ln -s "$base/sha256/$h/$h.wav" "$w/media/$h.wav"
done
python3 "$w/repo/docs/implementation/v0.1.6/multimodal-r1/release/restore_joint_inputs.py" --git-source "$w/repo" --archive "$base/sha256/2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d/archive.zip" --media-source "$w/media" --output "$w/restored"
python3 "$delivery/build_catalog.py" --repo "$w/repo" --restored "$w/restored" --output "$w/rebuilt"
cmp "$delivery/catalog-r2.json" "$w/rebuilt/catalog-r2.json"
cmp "$delivery/source-pins-r2.json" "$w/rebuilt/source-pins-r2.json"
test -z "$(git -C "$w/repo" status --porcelain)"
```

If local cache is missing, retrieve the archive and three original WAVs by the exact Drive IDs listed in the manifest using the user's existing Drive access, then verify every SHA-256 before populating hash-named storage. For Git objects, initialize a bare repository, fetch the 13 exact commits from the original GitHub repository (or an existing local repository holding the exact objects), retain each under `refs/learn-kg/pins/<sha>`, and verify the refs. Use the restore tool's exact byte checks, not latest branch content. Remote re-fetch from scratch is not yet tested in this turn. Never write substitute audio or fabricate source bytes if a pin is unavailable. No learner efficacy or public rights claim.

## Attempts and methods

- Latest design/PR read: no acceptance yet, no duplicate dispatch. Guessed 0.1.6 release README path returned 404; corrected native tree discovery job_01M9ZKYS420060X6FX0Q3XD4CW EXIT0. Read actual restore-disposition and frozen v0.1.1 archive record. Drive search B049 returned empty; resolved exact original archive ID from freeze record instead. Drive project folder listing and archive/WAV metadata readbacks succeeded; transfer folder listing empty, no reliance on it. Do not treat metadata as audio byte verification. No credentials or raw protected content placed in Git.
- Actual hash-verified copy/readback job_01M9ZM0SSR00MKG5ZC5Q7ZPJ4Y EXIT0, five assets created with no overwrite, same host, owner-readable; no changes to Drive. First fresh restore job_01M9ZM1JBT00JS7AJJQ757SDNH EXIT1: exact previous checkout lacked historical commit 1ee30eab... content. Prior job command showed separate Git-source checkout was required. Verified prior local Git object job_01M9ZM2E6900PB0GJDNHZHJ28R EXIT0. Created local bare pin cache with 8 external commit refs + 1 predecessor, job_01M9ZM34CG002PJAJFM3PMYMFX EXIT0.
- Actual fresh checkout and input restore from stable cache job_01M9ZM3X4M00NWGSDVNTD5F392: INPUT_RESTORE_PASS (65+48+3+archive), but catalog stage EXIT1 lacked EV03 parent cfe9571e.... Source inspection: attempted wrong finalize.py path, 404; corrected release/finalize.py and evolution/evolution.py. Needed four further immutable runtime/adoption provenance commits, not merely file dependency pins. First retry job_01M9ZM598F00SRHJGT60YYXTV2 EXIT255 reverse SSH banner timeout, no work performed. Retried with longer connection timeout; job_01M9ZM7M2M003BH0GDRQAMAZ9W EXIT0: 13 total refs, 26M Git cache, actual rebuilt catalog and source pins byte-identical, clean detached checkout, no runtime comparison. Full raw terminal receipts recorded in durable-source-preflight.json. Preserve negative outcomes. Lesson: durable recovery must include resolver/qualification Git commit closure as well as raw inputs and archive.
- Historical +12 raw lookup attempts all NOT_FOUND, original pointers preserved in #183/7774235076: 215 direct/408 unavailable/297 unchecked of 920. No new audio needed. FC00/FC01 formal credit not claimed; inherit these exact candidate receipts after design freeze and verify source invariance. Actual installed core workflow is next, not a claimed result of this preflight.
