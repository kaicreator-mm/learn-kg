# AP02 Python SDK installation

This package is a scoped engineering interface, not a full HSK teaching engine. It requires an explicit immutable predecessor checkout, restored inputs, and AP00 catalog; no canonical knowledge files or media are packaged.

From the version implementation root, run:

    python3 sdk/stage_package.py /tmp/learn-kg-package-new
    python3 -m pip install /tmp/learn-kg-package-new

The staging directory must be new and outside the repo. The exact jsonschema and setuptools versions reflect the existing actual home CPU environment; installation in an offline environment may use verified preinstalled dependencies and `--no-build-isolation --no-deps`. Use a separate environment because the frozen AP01 validation modules retain their existing module names. The public API is `learn_kg_consumer.configured(repo, restored, catalog_path)` and `sdk.command(request)`. Use `build_server(sdk.command)` and the returned ephemeral capability with `CAPABILITY_HEADER` for loopback Node calls. Use `bridge/command_client.mjs` with the AP03 Consumer (bounded lifecycle timeout 135s, interactive timeout 20s); the original AP03 fixture helper has a fixed 20s timeout and is not adequate for a cold real source verification; never publish the server or persist its capability. Explicitly CLOSE sessions, and shut down the HTTP server. No downstream product, learner scoring claim, or human audio playback validation.

## Initialization failure and recovery (AP02 P1)

OPEN and the new session of SWITCH are published only after actual initialization completes. A rejected initialization is cleaned on its owner thread. If initialization exceeds the bounded deadline, the response is HOLD (INITIALIZATION_DRAINING or INITIALIZATION_TIMEOUT), not OPENED. The SDK retains the initializing session and refuses a competing OPEN until its worker has exited and acquired resources have been cleaned; query exposes no READY routes during that interval. Retry OPEN with a fresh request ID after drain. The old session of a failed SWITCH has already been closed; do not replay its ticket or response. No partial session identity is published and no false CLOSED receipt is returned. If cleanup itself cannot be verified, HOLD remains; do not start another session in that SDK instance. Diagnose the local runtime and restart the owning process if necessary. The local trusted constructor accepts an open_timeout (default 120s, at most 120s) for bounded initialization; it is not a wire field or an authorization gate.
