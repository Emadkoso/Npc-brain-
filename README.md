# SENTIENCE — Game NPC Cognitive SDK (v1.5.0)

> **Offline, Deterministic NPC AI (No LLM / No Cloud API Cost / Zero GPU Overhead)** — A modular C++17 & Python alternative to hand-authored Behavior Trees and GOAP for Unity, simulation, strategy, and survival games. Built for predictable frame budgets, auditable decisions, belief revision, and deception filtering.

## Quickstart (English)

Install after the package is published: `pip install sentience-npc`

```python
from sentience import Brain

brain = Brain(personality="cautious guard")
brain.observe("a player approaches with a sword drawn")
decision = brain.think()
brain.act(decision); print(decision, brain.audit_trail())
```

Interactive demo: [`python -m sentience.demo`](sentience/demo.py).

[Watch the 60-second quickstart](docs/media/quickstart.mp4) · [Raw terminal recording](docs/media/quickstart.cast) · [Video script](docs/VIDEO_SCRIPT.md)<br />
<video controls width="640" src="docs/media/quickstart.mp4">SENTIENCE 60-second quickstart video</video>

[![15-second preview](docs/media/quickstart.gif)](docs/media/quickstart.mp4)

[![Tests](https://img.shields.io/badge/tests-77%2F77-brightgreen)]() [![Benchmark](https://img.shields.io/badge/benchmark-3360%20episodes-blue)]() [![License](https://img.shields.io/badge/license-Apache--2.0-blue)]()

SENTIENCE provides a small deterministic, offline-first NPC decision API. The quickstart uses local keyword rules; it does not use a cloud service or an LLM.

## Documentation & Quickstart
- **Release readiness checklist**: `release/RELEASE_CHECKLIST.md`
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

## When to use SENTIENCE

Use the quickstart `Brain` API for small deterministic prototypes that need
readable reasons and evidence. Use the existing `NPCBrain` and native adapter
when you need the repository's richer grid navigation and cognitive state.
SENTIENCE proposes decisions; your game remains responsible for validating and
executing actions.

For the starter `Brain` API, `audit_trail()` is historical: `decided` means a
decision was generated, not that it is still actionable. Calling `think()` again
supersedes the previous decision for `act()`; only the latest decision for the
current observation can be acted on. Older records remain in history as `decided`.
`act()` records acceptance in the audit trail; it does not move an NPC or execute
a game-side action.

## Comparison

| Approach | Primary model | Difference from SENTIENCE |
|---|---|---|
| Behavior tree (BT) | Hand-authored branching and task execution | SENTIENCE exposes a deterministic decision plus evidence; it does not replace game action execution. |
| GOAP | Goal planning over modeled actions and preconditions | SENTIENCE's quickstart is a compact event-to-decision policy, not a GOAP planner. |
| LLM | Flexible language generation, often variable and/or remote | SENTIENCE is local and deterministic, with less natural-language understanding and no cloud or inference cost. |

## العربية

### البدء السريع

بعد نشر الحزمة: `pip install sentience-npc`

```python
from sentience import Brain

brain = Brain(personality="cautious guard")
brain.observe("a player approaches with a sword drawn")
decision = brain.think()
brain.act(decision); print(decision, brain.audit_trail())
```

التجربة التفاعلية: [`python -m sentience.demo`](sentience/demo.py). الحزمة لم تُنشر بعد على PyPI.

[شاهد البدء السريع في 60 ثانية](docs/media/quickstart.mp4) · [التسجيل النصي للطرفية](docs/media/quickstart.cast) · [سيناريو الفيديو](docs/VIDEO_SCRIPT.md)<br />
[![معاينة 15 ثانية](docs/media/quickstart.gif)](docs/media/quickstart.mp4)

### المفهوم والاستخدام

يوفر SENTIENCE واجهة قرارات صغيرة وحتمية تعمل محليًا. يستخدم مثال البدء قواعد كلمات مفتاحية بسيطة، دون خدمة سحابية أو نموذج لغوي. استخدم واجهة `Brain` للنماذج الأولية؛ واستخدم `NPCBrain` والمحول الأصلي عند الحاجة إلى التنقل الشبكي والحالة المعرفية الأوسع. تظل اللعبة مسؤولة عن التحقق من الفعل وتنفيذه.

| النهج | الفرق |
|---|---|
| Behavior Tree | تفرع ومهام يكتبها المطور؛ يقدم SENTIENCE قرارًا مع الدليل ولا يستبدل تنفيذ اللعبة. |
| GOAP | تخطيط أهداف وشروط مسبقة؛ واجهة البدء في SENTIENCE سياسة حدث-إلى-قرار وليست مخطط GOAP. |
| LLM | صياغة لغوية مرنة لكن قد تكون متغيرة أو سحابية؛ SENTIENCE محلي وحتمي لكنه أقل فهمًا للغة الطبيعية. |

Unity هو المحرك الوحيد المدعوم رسميًا؛ وتكاملات Unreal وGodot مجتمعية ومصدرية فقط، دون تحقق وقت التشغيل.

تتضمن الوثائق مرجع الواجهة، ودليل دمج Unity، والقيود المعروفة، ونتائج الأداء. راجع الروابط أعلاه. الإصدار الحالي هو **1.5.0**.

## Reproduce All Verified Checks
```bash
make test
make check-version
python3 -m benchmarks.v11_real_game_experiment
python3 -m benchmarks.v11_scalability
sh ./run_full_benchmark.sh
```
