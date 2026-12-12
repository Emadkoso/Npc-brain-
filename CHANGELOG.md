# SENTIENCE Changelog

## 1.5.0

- Added a CI job that builds wheel and sdist distributions, validates metadata with Twine, computes SHA-256 checksums, installs the wheel in isolation, and retains the artifacts.
- Fixed the README release checklist link formatting and aligned the release manifest with the merged main commit.
- Recorded successful post-merge CI evidence in the release checklist.

- Added the evidence-based 1.5.0 release checklist and corrected the release manifest to identify the actual preparation branch and main baseline.
- Fixed release archive completeness by including `pyproject.toml`, rebuilding the output directory cleanly, and adding an isolated archive-install CI smoke test.
- Included Apache-2.0 `LICENSE` and `NOTICE` files inside the standalone Unity UPM package.
- Enabled push CI for the release candidate and repair branches; refreshed the release manifest without claiming publication readiness.
- Clarified that the starter `Brain` audit trail is historical and that `decided` does not mean an action is still pending.
- Added a public Universal NPC Adapter lifecycle around an opaque per-NPC C handle.
- Added unique decision IDs, supersession, cancellation, and terminal feedback states.
- Added independent native adapter handles and save/load state support.
- Added Unity managed P/Invoke bindings and a `SafeHandle` resource wrapper.
- Added Unity pending-decision registry, shutdown interruption signaling, and fallback behavior for unavailable native libraries.
- Added Unity NavMesh action-executor and observation-source source examples.
- Added the beginner-facing deterministic Python `Brain` API, audit trail, interactive demo, and focused tests.
- Added a bilingual quickstart, time-coded silent video, 15-second preview, and asciinema terminal capture.
- Added tag-triggered release validation and an explicitly confirmed, manual-only TestPyPI workflow; neither creates a GitHub Release or publishes to PyPI.
- Archived Unreal and Godot integrations as community-maintained, source-level only; neither has runtime verification or official support.
- Added production, ABI, lifecycle, engine, compatibility, and benchmark documentation.
- Licensed the SDK under Apache-2.0; the previous proprietary terms are preserved in `archive/`.

## Known verification limitations

- SENTIENCE 1.5.0 was successfully uploaded to TestPyPI via GitHub Actions Trusted Publishing. A clean-environment install check from TestPyPI is added to CI; installation verification remains pending until that job passes.
- Unity runtime validation depends on an Editor and Play Mode environment.
- Unity has source examples, but no existing-NPC scene runtime evidence.
- Pending-action teardown is not demonstrated in an engine runtime.

## العربية

### الإصدار 1.5.0

- إضافة بناء آلي لحزم wheel وsdist وفحص بياناتها الوصفية وحساب SHA-256 واختبار تثبيت wheel في بيئة معزولة.
- إصلاح تنسيق رابط قائمة التحقق من الإصدار وتحديث بيان الإصدار وفق commit الدمج الفعلي.
- تم نشر SENTIENCE 1.5.0 بنجاح على TestPyPI باستخدام GitHub Actions Trusted Publishing؛ ويجري التحقق من تثبيتها في بيئة نظيفة عبر CI.
- توحيد بيانات الإصدار وإضافة فحوصات آلية لها.
- Unity هو المحرك المدعوم رسميًا الوحيد؛ مواد Unreal وGodot مجتمعية ومصدرية فقط، ولم تُتحقق أثناء التشغيل.
- اعتماد ترخيص Apache-2.0 وأرشفة شروط الترخيص التجاري السابقة.
- إضافة واجهة Python حتمية مبسطة وسجل تدقيق وعرض طرفي واختبارات مركزة.
