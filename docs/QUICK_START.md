# SENTIENCE Quick Start

## Available validation levels

Use source examples only after applying the engine's native build instructions.
No engine integration should be enabled solely because source or a managed
compiler check succeeds.

## Core workflow

1. Create one cognitive handle per NPC.
2. Submit game observations.
3. Request a decision.
4. Use the returned decision ID.
5. Validate and execute the action in the game.
6. Report accepted, rejected, completed, interrupted, or failed.
7. Save, restore, or destroy the cognitive handle.

SENTIENCE does not receive an action-success assumption. The game owns
movement, physics, collision, animation, navigation, and combat.

## Native C lifecycle

```c
SentienceAdapterHandle* npc = NULL;
SentienceAdapterConfig config;
memset(&config, 0, sizeof(config));
config.struct_size = sizeof(config);
config.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
config.seed = 42;
config.max_energy = 100.0f;
config.budget = sentience_default_config();

SentienceStatus status = sentience_adapter_create(&config, &npc);
/* Submit one versioned SentienceAdapterObservation, then Decide. */
/* Submit terminal feedback using the exact SentienceDecisionId. */
/* Call sentience_adapter_save/load/destroy as required. */
```

## Unity

Use `SentienceExistingNpcBridge` with concrete implementations of
`ISentienceObservationSource` and `ISentienceActionExecutor`. The demo package
includes `SentienceExistingNpcObservationSource` and
`SentienceExistingNpcNavMeshExecutor` source examples. Both preserve the
NavMeshAgent/existing game action authority; they do not prove a runtime Unity
integration until Play Mode is exercised.

## Unreal

Attach `USentienceUniversalNpcComponent` to an existing actor and bind
`OnActionRequested` and `OnCancelRequested`. The actor's existing controller
and movement system remain responsible for execution and feedback.

## Godot

Attach `SentienceExistingNpcBridge` to an existing `Node2D` or
`CharacterBody2D` and provide `capture_sentience_observation()` plus
`request_sentience_action()`. Keep movement and animation on the existing NPC.
A 3D/`CharacterBody3D` implementation is not included.
