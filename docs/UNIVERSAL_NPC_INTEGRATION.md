# Universal NPC Integration Architecture

Unity is the only officially supported engine. Unreal and Godot rows describe
community-maintained, source-level material without runtime verification.

## ملخص بالعربية

يوضح هذا المستند حدود ربط الملاحظات والقرارات والتنفيذ مع NPC موجود. اللعبة مسؤولة عن التحقق من الأفعال وتنفيذها وإرسال نتيجة التنفيذ الفعلية. Unity هو المحرك المدعوم رسميًا الوحيد.

## Boundary

```text
Existing NPC perception
    -> game-specific observation mapping
    -> SENTIENCE ABI v1 Observe / Decide
    -> game-specific action request
    -> original game validator and executor
    -> actual Accepted / Rejected / Completed / Interrupted / Failed feedback
    -> SENTIENCE ABI v1 Feedback
```

Engine adapters are additive components. They do not own or replace an NPC's
transform, physics body, animator, navigation agent, controller, or behavior
tree. They submit observations and publish action requests. The game validates
the request and remains the only system that can execute it.

## Action contract

1. A game observation source maps data it actually has to ABI v1 fields.
2. `Observe` may run while an earlier decision is pending.
3. `Decide` returns a unique decision ID and may name the preceding
   nonterminal decision as superseded.
4. The integration requests cancellation of that old decision from SENTIENCE
   and asks the game's executor to interrupt it. SENTIENCE cannot stop the
   action itself.
5. The game validates the new action. It reports `ACCEPTED` only after
   accepting the request; acceptance is not completion.
6. The game reports the actual terminal outcome. Later observations report
   world effects; feedback alone does not invent them.
7. Duplicate, unknown, cross-NPC, or invalid-transition feedback is rejected
   by the ABI.

Same-handle native calls must be serialized. Async engine callbacks should
marshal feedback onto that NPC's owning/game thread before calling the ABI.

## Observation boundary and extensibility

ABI v1 currently supports grid cells, position, energy, goal, key state, last
action event, damage, and a decision-causation ID. It does not interpret
arbitrary entities, dialogue, continuous-world geometry, engine-specific
threats, or arbitrary action sets. An engine adapter must not imply that these
unmapped values affect cognition.

Add perception without breaking ABI v1 by defining a new versioned struct or
new additive entry point, keeping the existing v1 types and functions
unchanged. Do not overload reserved bytes or reinterpret existing fields.
Game-specific perception remains in the engine adapter until a matching native
cognitive capability is implemented and tested.

## Engine implementations in this branch

| Engine | Adapter source | Execution boundary | Verification |
|---|---|---|---|
| Unity | `SentienceExistingNpcBridge` plus `SentienceUniversalAdapter` C# P/Invoke wrapper | `ISentienceActionExecutor`; game component validates, dispatches through existing movement system, then reports feedback | Managed ABI consumer and native library tested; no Unity Editor/runtime available |
| Unreal 5 | `USentienceUniversalNpcComponent` | Blueprint multicast request/cancel delegates; existing controller/behavior tree handles execution and calls feedback | Source-level only; UnrealBuildTool/Editor unavailable |
| Godot 4 | GDExtension `SentienceNpcAdapter` plus `SentienceExistingNpcBridge.gd` | Existing executor node receives action dictionaries and reports actual results | Source-level only; Godot and godot-cpp unavailable |

These are adapter components and integration entry points, not proof of an
engine-running demo. The existing Unity and Godot sample agents still contain
their own demo movement logic; they are not represented as the existing-NPC
validation requested for this phase. No engine-specific scene has been
executed here.

## Fallback, ownership, and lifecycle

- The Unity wrapper uses a `SafeHandle`; unavailable libraries or missing ABI
  symbols are reported, and the bridge does not move or disable the NPC.
- Unreal and Godot own one opaque adapter handle per component/object and
  destroy it on component/object teardown.
- Save/load delegates to the native opaque state format. Game-side movement,
  active engine tasks, animation, and physical state are saved by the game.
- A game executor must resolve pending actions during scene unload/destruction
  and report an appropriate terminal result before the cognitive handle is
  destroyed where practical.
- Missing native runtime, invalid observations, and rejected requests are
  surfaced as errors/statuses. They do not authorize a synthetic success or
  movement fallback.

## Performance and verification limits

The managed portable check calls the public C ABI and checks struct layout,
decision/feedback lifecycle, save/load, and missing-library behavior. It is not
an engine benchmark. Per-engine CPU, memory, frame-time impact, navigation
overhead, crowd scaling, and long-run stability remain unmeasured. No Unity,
Unreal, or Godot runtime claim should be made until its real project is built
and exercised with an NPC that demonstrably predates adapter attachment.
