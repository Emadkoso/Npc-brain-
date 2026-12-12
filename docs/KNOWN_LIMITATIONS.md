# Known Limitations and Compatibility Matrix

## ملخص بالعربية

يوضح هذا المستند حدود التحقق والقيود المعروفة. النواة الأصلية واختبارات الواجهة المحمولة لا تثبت عمل محرك لعبة؛ Unity هو الدعم الرسمي الوحيد، وUnreal وGodot مجتمعيان ومصدريان فقط.

## Classification

| Integration | Source exists | Build evidence | Runtime evidence | Existing-NPC evidence | Classification |
|---|---:|---:|---:|---:|---|
| Native adapter | Yes | Yes, local C++ shared library and C consumer | Native test process only | Not applicable | RUNTIME TESTED |
| Unity | Yes | Portable .NET wrapper only; not Unity | No | No | SOURCE ONLY |
| Unreal Engine 5 | Yes | No Unreal build | No | No | SOURCE ONLY |
| Godot 4 | Yes | No GDExtension build | No | No | SOURCE ONLY |

## Compatibility limitations

- Unity bridge scripts have not been compiled by Unity Editor. The packaged
  native library is Linux x86_64 only.
- No concrete Unity observation source or action executor is supplied.
- UnrealBuildTool/UHT have not validated the plugin. A concrete Unreal
  executor and observation source are absent. The native path now checks both
  the repository-relative layout and `Source/ThirdParty/sentience`, but this
  fallback is not UBT-validated.
- Godot GDExtension/GDScript are unbuilt. The current bridge is typed for
  `Node2D`; a `Node3D` / `CharacterBody3D` integration path is absent.
- ABI v1 processes grid and scalar fields only; it is not universal perception
  for entities, dialogue, continuous geometry, or arbitrary action schemas.
- Same-handle ABI calls must be serialized externally.
- Engine bridges do not yet provide a verified pending-action drain protocol
  at NPC destruction or scene unload. A cancellation request is not proof of
  cancellation, and unresolved actions remain a lifecycle risk.
- No Phase 3 crowd, latency, memory, or managed-versus-native benchmarks have
  been collected.
- CI definitions were inspected but no GitHub Actions run or branch-protection
  configuration was verified.

Passing native or portable managed tests does not upgrade an engine's
classification. See the [production guide](PRODUCTION_INTEGRATION.md) and
[performance report](PERFORMANCE_SCALABILITY_REPORT.md).
Unity is the only officially supported engine. Unreal and Godot source is
community-maintained and has no runtime verification.
