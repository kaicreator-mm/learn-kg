# AP02 Python SDK installation

This package is a scoped engineering interface, not a full HSK teaching engine. It requires an explicit immutable predecessor checkout, restored inputs, and AP00 catalog; no canonical knowledge files or media are packaged.

From the version implementation root, run:

    python3 sdk/stage_package.py /tmp/learn-kg-package-new
    python3 -m pip install /tmp/learn-kg-package-new

The staging directory must be new and outside the repo. The exact jsonschema and setuptools versions reflect the existing actual home CPU environment; installation in an offline environment may use verified preinstalled dependencies and `--no-build-isolation --no-deps`. Use a separate environment because the frozen AP01 validation modules retain their existing module names. The public API is `learn_kg_consumer.configured(repo, restored, catalog_path)` and `sdk.command(request)`. Use `build_server(sdk.command)` and the returned ephemeral capability with `CAPABILITY_HEADER` for loopback Node calls. Use `bridge/command_client.mjs` with the AP03 Consumer (bounded lifecycle timeout 135s, interactive timeout 20s); the original AP03 fixture helper has a fixed 20s timeout and is not adequate for a cold real source verification; never publish the server or persist its capability. Explicitly CLOSE sessions, and shut down the HTTP server. No downstream product, learner scoring claim, or human audio playback validation.
