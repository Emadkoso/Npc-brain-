# SENTIENCE 1.5.0 Release Checklist

This document is the release gate for the Apache-2.0 distribution. A checked item must have reproducible evidence; source presence alone is not runtime validation.

## Confirmed on the current `main` baseline

- [x] Repository license metadata identifies Apache-2.0.
- [x] Root `LICENSE` contains Apache License 2.0.
- [x] Root `NOTICE` states the current distribution license and clarifies that archived proprietary terms are historical only.
- [x] Unity UPM package includes its own `LICENSE` and `NOTICE`.
- [x] Source archive includes `pyproject.toml`, `LICENSE`, and `NOTICE`.
- [x] CI archive smoke test installs the generated source archive into an isolated virtual environment.
- [x] Release version is consistently set to 1.5.0 by `make check-version`.
- [x] CI for merge commit `6deb03e554b577696602164cb0c47b041f558299` completed successfully: 6/6 jobs, including Python 3.9–3.12, native adapter lifecycle/ASan, examples, benchmark/scalability smoke checks, archive installation, and portable Unity core build/test.

## Still blocking a fully verified public release

- [ ] Build a fresh source archive from the exact release commit and retain its SHA-256.
- [ ] Build wheel and sdist from the exact release commit; inspect contents and metadata.
- [ ] Confirm TestPyPI Trusted Publishing environment and run the manual TestPyPI workflow. A prior attempt was blocked by DNS; no successful TestPyPI upload is recorded.
- [ ] Install the TestPyPI artifact in a clean environment and run import/API smoke tests.
- [ ] Validate the Unity package inside the Unity Editor and a Play Mode scene with an existing NPC. Portable .NET compilation is not Unity Editor runtime validation.
- [ ] Keep Unreal and Godot explicitly marked source-only until each engine has a runtime integration test.
- [ ] Review dependency/license notices for all distributed third-party components.
- [ ] After all selected release gates pass, create the immutable `v1.5.0` tag and GitHub Release with source archive, wheel, sdist, checksums, and release notes.

## Release truth

- Target version: **1.5.0**
- License: **Apache-2.0**
- Current status: **prepared, not published**
- Engine validation: **Unity pending Editor/Play Mode; Unreal and Godot source-only**
- Package registry: **not published**
- Final tag / GitHub Release: **not created**

Do not set `publish_ready` to true or describe the release as published until the blocking evidence above is attached to the exact release commit.
