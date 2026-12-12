# ABI and Decision Lifecycle Reference

## ملخص بالعربية

يوثق هذا المرجع تخطيط ABI وحالات القرار والتغذية الراجعة ودورة حياة الموارد. يجب تسلسل استدعاءات المقبض الواحد وإبلاغ النواة بنتيجة الفعل الفعلية.

## ABI v1

The additive Universal NPC Adapter ABI is declared in
`sentience/core/native/include/sentience_c_api.h`. ABI version macros are
`SENTIENCE_ADAPTER_ABI_MAJOR` and `SENTIENCE_ADAPTER_ABI_MINOR`. Existing
`sentience_brain_*` declarations remain present.

Public adapter entry points:

- `sentience_adapter_get_abi_version`
- `sentience_adapter_create`
- `sentience_adapter_observe`
- `sentience_adapter_decide`
- `sentience_adapter_request_cancel`
- `sentience_adapter_feedback`
- `sentience_adapter_save`
- `sentience_adapter_load`
- `sentience_adapter_destroy`

Status codes include invalid argument, ABI mismatch, undersized structure,
invalid state, stale observation, unknown decision, duplicate feedback,
invalid transition, insufficient buffer, unsupported state version, corrupt
state, and allocation failure. See the header for exact enum values.

Input pointers are borrowed only during a call. Save output storage belongs to
the caller. Each adapter handle belongs to one NPC. Calls against one handle
must be serialized; no same-handle locking is provided by the ABI.

## Decision states and semantics

```text
Issued -> Accepted -> Completed | Interrupted | Failed
   |          |
   |          +------> Rejected is not a valid accepted-action transition
   +-> Rejected | Completed | Interrupted | Failed
   |
   +-> CancelRequested -> actual terminal result from the game
```

`Accepted` is not completion. `request_cancel` records a cancellation request;
it does not cancel engine work. A later actual completion after a cancellation
request is accepted by the ABI because the action may have won the race.
Terminal feedback is one-shot. Duplicate terminal feedback and feedback for an
unknown or other-NPC decision are rejected.

The current engine bridges supersede the latest prior nonterminal decision,
not an arbitrary set of active game actions. Executors must use decision IDs
for all asynchronous feedback. Multiple native decisions can be outstanding,
but engine-level pending tracking and teardown draining are not yet proven.

## Current tested evidence

`sentience/core/native/tests/adapter_consumer.c` is a C consumer of the public interface. It
tests multiple decision IDs, supersession, cancellation followed by actual
completion, out-of-order feedback, duplicates, unknown IDs, save/load, old C
API compatibility, independent handles, and repeated native lifecycle.

Run:

```sh
make -C sentience/core/native test test-asan
```

This does not test Unity runtime behavior, asynchronous game callbacks, or safe
engine-object destruction while actions are active.
