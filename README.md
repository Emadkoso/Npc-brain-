# SENTIENCE — Game NPC Cognitive SDK (v1.5.0)

[![Tests](https://img.shields.io/badge/tests-63%2F63-brightgreen)]()
[![Benchmark](https://img.shields.io/badge/benchmark-3360%20episodes-blue)]()
[![License](https://img.shields.io/badge/license-Proprietary-orange)]()

A **zero-dependency** (`stdlib` only for Python 3.9+, `.NET Standard 2.1` for Unity) behavioral cognitive brain for game NPCs: partial-observability belief mapping, structured sign deception detection with claim aging, operational homeostasis, anti-stuck escape recovery, budgeted A*/BFS planning, prediction-error learning, save/load serialization, and meta-monitoring.

> **Deterministic & Bounded**: 100,000-tick single-NPC run confirmed `0.0 KB` process RSS growth between tick 10,000 and tick 100,000 (`291,868 KB` steady RSS).  
> **Measured Python Throughput**: Results vary substantially with instrumentation and workload; the current full benchmark measured `32.8 FPS` at 200 NPCs over 50 ticks. See `docs/LIMITATIONS.md` for native and Python measurements and their conditions.

## Documentation & Quickstart
- **API Reference**: `docs/API_REFERENCE.md`
- **Universal NPC Adapter ABI**: `docs/UNIVERSAL_NPC_ADAPTER.md`
- **Production Integration Status**: `docs/PRODUCTION_INTEGRATION.md`
- **Known Limitations & Compatibility**: `docs/KNOWN_LIMITATIONS.md`
- **ABI & Decision Lifecycle**: `docs/ABI_LIFECYCLE_REFERENCE.md`
- **Performance Evidence**: `docs/PERFORMANCE_SCALABILITY_REPORT.md`
- **Unity Existing-NPC Tutorial**: `docs/UNITY_EXISTING_NPC_TUTORIAL.md`
- **Unity Quickstart & Troubleshooting**: `docs/UNITY_QUICKSTART.md`
- **Honest Limitations**: `docs/LIMITATIONS.md`
- **Unity Demo Project**: `examples/unity/SentienceDemo/` (Unity Editor/Play Mode validation is pending)
- **Community integrations**: Unreal and Godot source-only materials are maintained in `docs/community/`; they are not officially supported or runtime-verified.

## TII 2.0 Cognitive Engine

`sentience.tii` provides the domain-independent TII 2.0 memory, knowledge graph,
evidence, temporal, prediction, decision, execution, and self-evaluation layers.
It is integrated into `NPCBrain` and is included in JSON save/load snapshots:

```python
from sentience import NPCBrain, TIIEngine

brain = NPCBrain(seed=0)
tii = TIIEngine(seed=0)
tii.observe("gate", {"open": True}, source="sensor", evidence_level="verified_fact")
decision = tii.make_decision(
    goal="cross",
    alternatives=[{"name": "wait"}, {"name": "cross"}],
    chosen_option="cross",
)
```

## العربية

SENTIENCE SDK مفتوح المصدر لبناء عقول سلوكية حتمية لشخصيات الألعاب. **Unity هو المحرك الوحيد المدعوم رسميًا**؛ وتكاملات Unreal وGodot مجتمعية ومصدرية فقط، دون تحقق وقت التشغيل. يعمل المحرك الأساسي محليًا، وتُسجّل القرارات في سجل قابل للفحص.

تتضمن الوثائق مرجع الواجهة، ودليل دمج Unity، والقيود المعروفة، ونتائج الأداء. راجع الروابط أعلاه. الإصدار الحالي هو **1.5.0**.

## Reproduce All Verified Checks
```bash
make test
make check-version
python3 -m benchmarks.v11_real_game_experiment
python3 -m benchmarks.v11_scalability
sh ./run_full_benchmark.sh
```
