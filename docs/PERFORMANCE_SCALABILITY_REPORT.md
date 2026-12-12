# Performance and Scalability Report

## ملخص بالعربية

يعرض التقرير قياسات Python والنواة الأصلية وظروف تشغيلها وحدودها. لا تُعد هذه النتائج قياسات لأداء محرك لعبة؛ وتكاملات Unreal وGodot مجتمعية ومصدرية فقط دون تحقق وقت التشغيل.

## Status: limited Python/native batch measurements; no cross-engine measurements

The existing native batch benchmark was run, but it does not meet the Phase 3
workload or metric requirements. It covers only 200, 1,000, and 2,000 NPCs;
uses a 5x5 observation with a small wall arrangement; reports FPS and process
RSS but not p50/p95/p99 decision latency; and does not measure the new adapter
ABI or an engine bridge. Its output is preserved below for transparency, not
as a production performance claim.

It does not cover 1, 10, 50, 100, or 500 NPCs, realistic mixed world dynamics,
staggered scheduling, managed bridge cost, or engine frame impact. Do not
infer engine performance from this native batch benchmark or the portable C#
ABI consumer. It is not engine runtime data and does not verify Unity, Unreal, or
Godot behavior. Unity is the only officially supported game engine; Unreal and
Godot materials are community-maintained, source-level only, and unverified at
runtime.

## Captured native benchmark output

Command:

```sh
python -m benchmarks.v12_native_benchmark
```

Environment: Python 3.12.3, Linux x86_64, one CPU available to the process,
AMD EPYC 9V74 host. The benchmark's reported RSS is process high-water RSS.

```text
NPCs= 200 | lite=False | fast=False | C++ FPS= 8909.23 ( 0.112 ms/frame) | E2E(Py+C++) FPS=1540.07 | RSS=380124 KB
NPCs=1000 | lite=False | fast=False | C++ FPS= 1732.65 ( 0.577 ms/frame) | E2E(Py+C++) FPS= 168.84 | RSS=380124 KB
NPCs=1000 | lite=False | fast=True  | C++ FPS= 4171.40 ( 0.240 ms/frame) | E2E(Py+C++) FPS= 171.76 | RSS=380124 KB
NPCs=1000 | lite=True  | fast=True  | C++ FPS= 4218.33 ( 0.237 ms/frame) | E2E(Py+C++) FPS= 179.44 | RSS=380124 KB
NPCs=2000 | lite=True  | fast=True  | C++ FPS= 1926.56 ( 0.519 ms/frame) | E2E(Py+C++) FPS=  57.05 | RSS=380124 KB
```

The constant RSS value and difference between C++-only and end-to-end timings
are reported exactly as emitted; the harness does not isolate native per-NPC
memory or the C ABI adapter's marshaling overhead.

## Python cognitive-core scalability output

Command:

```sh
python -m benchmarks.v11_scalability
```

This benchmark imports the Python `sentience.NPCBrain`, not the C++ adapter or
an engine integration. It uses a 100x100 bordered grid with a goal and
positions NPCs in the interior; it does not create the requested realistic
mixed hazard/deception workload. Each non-staggered `fps` value is simulation
ticks per second for the whole NPC group; latency percentiles are individual
Python brain-step durations. Memory figures are Python-side estimates and
process RSS observations, not native allocations.

The command ran on Python 3.12.3, Linux x86_64, one CPU available to the
process, AMD EPYC 9V74 host. Results below are copied from its JSON stdout.
Memory is `estimated per-NPC KB / process RSS delta KB`.

| NPCs | Scheduler | Ticks | Group ticks/s | p50 ms | p95 ms | p99 ms | Memory KB/NPC | RSS delta KB |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | full | 100 | 1841.44 | 0.3522 | 0.4614 | 0.7381 | 126.312 | 2724 |
| 10 | full | 100 | 157.06 | 0.4185 | 0.4839 | 0.5748 | 167.281 | 10164 |
| 50 | full | 100 | 30.10 | 0.4314 | 0.4988 | 0.5866 | 172.504 | 45976 |
| 100 | full | 100 | 14.51 | 0.4472 | 0.5226 | 0.6298 | 173.780 | 76216 |
| 200 | full | 100 | 7.10 | 0.4530 | 0.5170 | 0.5699 | 175.113 | 152752 |
| 500 | full | 100 | 2.78 | 0.4556 | 0.5403 | 0.6273 | 173.751 | 415228 |
| 1000 | full | 100 | 1.36 | 0.4715 | 0.5475 | 0.6308 | 163.939 | 760444 |
| 200 | staggered, 4 groups | 100 | 6.19 | 0.4794 | 0.5245 | 0.5973 | 175.113 | 91104 |
| 1000 | staggered, 4 groups | 100 | 1.08 | 0.4903 | 0.9678 | 1.1541 | 163.939 | 479360 |

The same command includes single-NPC long runs:

| NPCs | Ticks | Group ticks/s | p50 ms | p95 ms | p99 ms | Memory KB/NPC | RSS delta KB |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,000 | 1485.49 | 0.4179 | 0.5151 | 0.8257 | 955.086 | 0 |
| 1 | 10,000 | 2085.19 | 0.2643 | 0.4601 | 0.5525 | 1686.508 | 4256 |
| 1 | 100,000 | 2421.92 | 0.2521 | 0.3281 | 0.4490 | 1685.992 | 121368 |

`ru_maxrss` in the native benchmark is a high-water mark. The Python
scalability runner executes multiple cases in one process, so RSS deltas can
depend on earlier cases and should not be read as isolated per-case memory
cost. The rising one-NPC estimated footprint across long-run cases needs
separate investigation before making a stability claim.

## Required reproducible report

For each engine and native-only run, record:

- Source revision and build configuration.
- Hardware, OS, compiler, runtime, and engine version.
- NPC count and workload composition (navigation, hazards, belief updates,
  observations, and action feedback).
- Full, cached, and staggered mode configuration.
- Warm-up and measurement duration.
- Per-decision latency p50/p95/p99, CPU, RSS, per-NPC memory, and frame/tick
  rate.
- Raw samples or machine-readable output, plus exact commands.

Until the requested harness and evidence exist, cross-engine and adapter-bridge
performance status remains **unmeasured**.
