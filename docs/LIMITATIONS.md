# Limitations & Honest Scope (v1.5.0)

## ملخص بالعربية

يوضح هذا المستند حدود الأداء والتحقق والتكاملات المتاحة، ويميّز بين القياسات المختبرية والضمانات العملية. لا يوجد تحقق من تشغيل Unity أو محركات المجتمع في بيئة الاختبار هذه.

1. **Python Marshaling Overhead vs. Native C++ Core**:
   - In the latest local `v12_native_benchmark` run, 1,000 NPCs measured **1,969 FPS** for full native steps and **4,280 FPS** for cached-fast calls. Python-to-C++ end-to-end results were **126–156 FPS** at 1,000 NPCs and **52.99 FPS** at 2,000 NPCs. Cached-fast skips full cognition only when the observation still supports a valid continuation; these are benchmark measurements, not cross-machine guarantees.
   - The AAA moving-crowd harness measured **366–392 frames/s** for 1,000 NPCs, with sparse observations. Real games should benchmark their own observation size, map complexity, and target hardware.
   - The full game-style Python benchmark measured **32.8 FPS** for 200 NPCs over 50 ticks (`p50=0.085 ms`, `p99=0.170 ms`). The Python-only scalability suite uses `tracemalloc` and measured **1.77 FPS** at 1,000 NPCs. Production crowd workloads should use the native core directly and validate on target hardware.
2. **ResourcePressure Scenario and Hazard Handling**:
   - Fixed native planning to invalidate cached routes when newly observed hazards or overlays change route costs, use observed lethal-damage levels in hazard avoidance, and prioritize known energy caches at low energy.
   - The deterministic `ResourcePressure` scenario now completes **30/30 seeds (100%)**. Its map generator now preserves the designed safe crossing cells; the previous `33.3%` figure included seeds where random walls unintentionally sealed the only non-lethal crossing, so the two results are not directly comparable.
3. **Engine-Level Compilation Pending**:
   - The portable C# cognitive core and native ABI bindings compile against `.NET Standard 2.1` with zero warnings; C# smoke checks for cache diversion and hazard replanning pass. Unity Editor/Play Mode and the Unity-specific `MonoBehaviour` scripts remain unverified because Unity is unavailable here. Unreal Engine 5 (`SentienceUE5`) and Godot 4 (`SentienceGDExtension`) are community-maintained, source-level only, and have no runtime verification; they are not officially supported. C ABI struct byte sizes (`32B` / `24B` / `48B` / `40B`) were verified programmatically.
4. **Structured Signs Only**: Deception detection works strictly on structured `SignClaim(kind, x, y)` perceptions, not natural-language dialogue.
5. **Operational Telemetry Only**: `stress`, `confidence`, `uncertainty`, `meta_awareness`, and `self_model` are strictly engineering control/telemetry variables, not claims of subjective experience.
6. **License and Repository Visibility Need Reconciliation**: The repository is publicly visible while `LICENSE_COMMERCIAL.txt` prohibits public redistribution of source. Resolve the intended source-availability and licensing model before distributing or selling the SDK.
