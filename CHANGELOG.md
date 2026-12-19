## Unreleased — QMS-METHQAL boolean input validation

## [Unreleased]

### Fixed
- Reject boolean values in QMS-METHQAL weight matrices and Al-Mizan numeric thresholds instead of silently coercing them to floats.

- Add explicit host-supplied evidence stances so verified agreement and contradiction are distinguished without inferring semantics from quote text.
- Add the stdlib-only BurhanGate facade with deterministic verdicts, optional QMS-METHQAL drift blocking, process-local SHA-256 receipts, reset isolation, tests, demo, and limitations documentation.


- Reject boolean values in QMS-METHQAL deviation and external vectors before numeric conversion; add regression tests for both paths.

## Unreleased — Standalone QMS-METHQAL Mithqal readout

- Expose `S_mithqal` as the Euclidean norm of the updated temporal Mithqal memory, without changing existing `S_rank` or `S_max` equations.
- Add a regression test for the new readout and a deterministic paired multi-seed benchmark covering the four documented synthetic stress regimes.
- Treat benchmark comparisons as exploratory until the suite is executed and its generator/protocol is independently reviewed.

- Add `QMSMethqal` as a standalone deterministic core engine with global `S_rank`, component-dominance `S_max`, and per-instance Mithqal memory.
- Export the engine from `burhan`, add recurrence/temporal-memory/spike/reset/input-validation tests, and document the bounded-input stability scope.
- Refactor the optional Agent Brain tool as a compatibility adapter over the same core implementation, avoiding duplicate QMS dynamics.
- Keep the engine read-only and experimental; dominant-component ranking is not a causal root-cause diagnosis or proof of deception.

## Unreleased — Experimental QMS-METHQAL Agent Brain bridge

- Add an opt-in, stateful, read-only QMS-METHQAL monitor to UniversalAgentBrain with the frozen p recurrence, EWMA Mithqal memory, and three documented readout scores.
- Preserve the existing Agent Brain defaults; require callers to provide standardized deviations and reset state between independent episodes.
- Add recurrence, memory-order, propagation, negative-control, reset, input-validation, and tool-registration tests; wire the tests into CI.
- Treat the integration as experimental; no claim of improved general agent reasoning, calibrated probability, causal diagnosis, or deployment readiness.

## Unreleased — CIM independent-event negative control

- Add a synthetic next-step negative control whose event labels are generated independently from observations using a separate deterministic PRNG stream.
- Compare frozen CIM features with threshold and MLP predictors plus a constant-prevalence AP baseline; report held-out prevalence and paired episode-bootstrap intervals.
- Add explicit protocol and regression tests for stream separation and forward feature/label alignment; results are a leakage/control diagnostic, not real-world validation.

## Unreleased — CIM hidden-topology stress evaluation

- Add a second synthetic stress environment with episode-specific hidden directed topology, heterogeneous local decay, weak noisy precursors, delayed latent impulses, and bounded propagation.
- Add deterministic generator, forward-label isolation, and non-degenerate prevalence regression tests.
- Add a frozen-equation benchmark against the existing threshold and MLP comparators, with held-out episodes and paired bootstrap reporting.
- Run the generator tests and benchmark in CI and retain the JSON report as an artifact; results remain synthetic and exploratory.

## Unreleased — Experimental Huber IRLS discovery fit

- Add an opt-in Huber IRLS fitting mode with MAD-based residual scale and robust-loss model selection; ordinary least squares remains the default.
- Extend the deterministic synthetic contamination benchmark to report OLS and Huber prediction error, holdout validation, and true-term recovery side by side.
- Treat Huber as experimental until the full contamination matrix and regression suite establish its behavior; no universal outlier-resistance claim is made.

## Unreleased — CIM rare-event generator correction

- Replace the high-prevalence stress generator with sparse observable precursors, delayed latent impulses, and one-step downstream load propagation.
- Add deterministic regression checks for event prevalence at all evaluated horizons to prevent degenerate all-positive AP results.
- Keep the CIM equation and parameters frozen; benchmark outcomes remain exploratory.

## Unreleased — CIM experimental reconstruction

- Add signed synchronous CIM reference dynamics, contraction bound and externally reset memory.
- Add unit tests and CI for Python 3.9 and 3.12; empirical validation remains open.

## Unreleased — Expanded Discovery Core contamination coverage

- Add 1% and 20% gross-outlier regimes alongside existing clean, Gaussian-noise, 5%/10% outlier, and combined-corruption cases.
- Report exact recovery of the known cubic term set, false terms selected, and true terms missed to expose model-selection instability separately from prediction error.
- Extend deterministic regression checks for the added regimes and metrics.

## Unreleased — NPC semantic memory conflict capacity

- Bound competing evidence to 32 records per entity/predicate; reject overflow without clearing conflict state or allowing an unsafe winner.
- Validate restored snapshots against the same conflict-capacity limit and add a C# regression check.

## Unreleased — Agent Brain fact-query routing

- Recognize possessive English pet-name questions, including straight and curly apostrophes, plus natural-language forms such as “What did I name my cat?”.
- Add regression coverage for these typed fact-query variants.

## Unreleased — AL-MIZAN claim-bound evidence hardening

- Add optional exact claim binding to evidence assessment; when a target claim is supplied, unbound or differently bound evidence cannot be selected.
- Normalize claim comparison only by whitespace and case, not semantic/fuzzy similarity.
- Reject duplicate evidence identifiers within one assessment so repeated records cannot silently affect ranking.
- Preserve the legacy unbound assessment call for backward compatibility; this remains metadata governance, not source-authenticity or objective-truth verification.

## Unreleased — Discovery Core noise and outlier robustness evaluation

- Record bounded, credential-redacted provider diagnostics in the Cerebras live pilot report so HTTP, quota, transport, and response-parsing failures can be distinguished without exposing secrets.
- Extend redaction coverage to quoted JSON credentials, bearer authorization values, and URL query tokens.

- Add a seeded six-regime stress benchmark covering clean observations, Gaussian noise, gross target outliers, and combined corruption.
- Report clean-function prediction error, observed holdout R², validation rate, and degradation relative to the clean regime.
- Add an optional multi-seed gplearn symbolic-regression comparator on the same deterministic train/holdout partitions, without making it a core dependency.
- Keep claims bounded: synthetic one-dimensional cubic target, fixed corruption models, and a non-budget-matched optional stochastic comparator.

## Unreleased — Active experiment selection benchmark

- Add a seeded synthetic comparison of disagreement-based candidate selection against random and boundary measurement policies.
- Measure one-observation hypothesis classification accuracy across three polynomial model pairs under fixed Gaussian noise.
- Keep the benchmark's scope explicit: supplied hypotheses and synthetic data only; no causal or real-world performance claim.

## Unreleased — Active experiment selection and partition wiring correction

- Wire the content-hash train/holdout partition into the actual discovery execution path; the earlier helper existed but the discovery method still used input-order splitting.
- Add deterministic candidate-experiment ranking by disagreement among competing fitted models, with per-model predictions and finite-input validation.
- Add regressions for order invariance, model compatibility, and selection of a discriminating candidate.
- Scope: disagreement is a heuristic, not calibrated uncertainty, causal identification, experiment execution, or proof of scientific truth.

## Unreleased — Discovery Core numerical stability and validation determinism

- Replace normal-equation least squares with column-scaled, re-orthogonalized modified Gram-Schmidt QR fitting to reduce numerical error on differently scaled predictors.
- Make holdout membership deterministic from canonical row content hashes, independent of input row order.
- Add regressions for row-order invariance, mixed predictor scales, and rank-deficient candidate rejection.
- Scope: improved numerical conditioning and validation reproducibility; this does not establish causal discovery, calibrated uncertainty, robustness to arbitrary noise, or scientific truth.

## Unreleased — BURHAN symbolic law discovery core

- Add a dependency-free, bounded polynomial discovery engine with compact model selection, train/holdout separation, and explicit empirical validation metrics.
- Add synthetic linear, quadratic, and interaction-law regression tests plus a reproducible hidden-law benchmark workflow.
- Document scientific limits: predictive fit is not causal proof or confirmation of a universal scientific law.

## Unreleased — Mobile Cerebras Agent Brain web app

- Add an Arabic-first, mobile-responsive browser interface for the existing BURHAN Agent Brain and Cerebras chat adapter.
- Keep the provider API key on the server and require a configured access password for chat requests.
- Carry a bounded memory snapshot through the user's browser storage to avoid reliance on ephemeral free-host filesystem storage.
- Add a Render Blueprint and deployment instructions; this is a single-user prototype and has not yet completed a live hosted provider test.

## Unreleased — Cerebras Agent Brain interactive integration

- Add a local interactive example that routes Cerebras chat-completions through `OpenAICompatibleChatAdapter` and `UniversalAgentBrain`.
- Persist memory under stable tenant, agent, and user identifiers so the same local user can resume memory after process restart.
- Read `CEREBRAS_API_KEY` from the environment only; document setup, data isolation, and the lexical-retrieval limitation.
- This is a local integration example, not a hosted multi-user service or evidence of a live provider run.

## Unreleased — Unity NPC world-boundary observations

- Expose the finite demo grid's one-cell perimeter as observed wall cells to NPCBrain.
- Prevent frontier exploration and safe-neighbor fallback from selecting out-of-bounds coordinates that cannot be projected onto the NavMesh.
- Preserve unknown-cell exploration inside the playable grid; this does not alter general NPCBrain behavior for unbounded worlds.

## Unreleased — Unity NavMesh target projection diagnostics

- Use each NavMeshAgent's area mask for strict destination projection and the bounded proximity probe.
- On target-projection rejection, expose the requested target, agent position/height, enabled and on-NavMesh state, area mask, triangulation vertex count, and a non-mutating 2m probe result.
- Display NavMesh source count, NavMeshData creation status, and runtime triangulation vertex count in the Unity demo HUD.
- Preserve strict destination rejection; diagnostics do not silently snap targets across obstacles or claim that NPC movement is fixed.
- Unity 2021.3.45f1 Play Mode validation remains required; GitHub CI does not execute the Unity Editor scene.

## Unreleased — Unity NavMesh movement executor state machine

- Extract NPC movement into a reusable executor with explicit Idle, Moving, Arrived, Blocked, and TimedOut states.
- Keep NavMeshAgent as the sole physical transform authority and synchronize logical grid position only from the actual transform after verified arrival.
- Reject replacement movement commands while an existing command is active; support explicit interruption.
- Validate NavMesh attachment, destination sampling, path presence/status, finite remaining distance, physical progress, and bounded execution time.
- Normalize movement failures into the NPCBrain blocked-feedback contract while preserving detailed executor diagnostics.
- Add Unity PlayMode contract tests for reachable physical movement, off-NavMesh rejection, and command lifecycle behavior. These tests require the pinned Unity Editor and are not claimed as executed by GitHub CI.

## Unreleased — Unity NavMesh NPC movement execution recovery

- Ensure the demo-owned NavMeshAgent is configured to execute movement and is not left stopped.
- Track physical progress separately from path validity; reissue stale paths and recover agents detached by runtime NavMesh updates.
- Report destination submission failures and bounded stall recovery rather than treating a complete path as proof of movement.

## Unreleased — Unity NavMesh stationary-agent diagnostics

- Add per-NPC HUD diagnostics for the latest NPCBrain command and target, NavMesh attachment, spawn sampling/Warp result, path status, velocity, and remaining distance.
- Use the diagnostics to distinguish brain-side waiting or missing movement targets from NavMeshAgent placement and path-execution failures.
- Keep the demo on the managed C# runtime path; this change does not qualify the Windows native plugin or claim a verified runtime movement fix.

## Unreleased — latest NPCBrain Unity 3D NavMesh qualification demo

- Add a standalone Unity 2021.3.45f1 NavMesh3D demo that resolves the current C# NPCBrain package directly from the canonical in-repository Unity package path.
- Exercise six independent NPCBrain instances with partial observations, NavMeshAgent host execution, key/door/goal progression, evidence claims, hazards, caches, and a runtime carving obstacle.
- Add Unity Edit Mode coverage for the current NPCBrain API, semantic-memory provenance, and isolated per-NPC belief state.
- Document the managed-runtime validation boundary and explicitly exclude Windows native DLL qualification.

## Unreleased — BURHAN documentation and engine evidence alignment

- Refresh the canonical project status, compatibility matrix, documentation index, product brief, architecture, limitations, production integration guide, and release checklist for the BURHAN v2.0.0 identity.
- Record the owner-provided Unity 2021.3.45f1 15-NPC demo and Godot 4 three-NPC demo as specific runtime demonstrations, not blanket production certification.
- Clarify Unity portable C# versus Unity Editor/Play Mode/exported-player evidence.
- Clarify Godot's documented 2D Node2D/CharacterBody2D bridge and that 3D support is not established.
- Update engine onboarding and existing-NPC tutorials with explicit host-executor, lifecycle, native-loading, fallback, export, and performance qualification requirements.
- Preserve legacy SENTIENCE package/source identifiers where required for compatibility and retain unresolved licensing/provenance boundaries.

## Unreleased — causal pilot report exit status

- Fix the causal-memory pilot's final exit check to read the report's actual per-case `pass` field.
- Return success only when all planned A/B/C/D trials completed and passed, with no failures or NOT_RUN cases.
- Add regression coverage for complete success, failed trials, and incomplete reports.

## Unreleased — causal pilot diagnostics and balanced execution

- Preserve provider exception type, sanitized exception message, and failure stage (http, json_parse, adapter, or grader) in causal memory pilot reports.
- Distinguish completed PASS / FAIL trials from NOT_RUN trials and report actual execution counts and per-arm denominators without converting skipped work into failures.
- Schedule the five distinct A/B/C/D trial blocks in balanced round-robin order so early provider aborts retain coverage across all four arms.
- Add offline regression coverage for balanced scheduling, partial-run accounting, and credential redaction. Live provider execution remains separately gated and capped at 20 requests / 15,000 tokens.

## Unreleased — causal memory A/B/C/D pilot

- Add a bounded four-arm Agent Brain memory evaluation: trusted synthetic fact (A), matched empty-memory abstention control (B), corrected counterfactual trusted fact (C), and provenance-tagged untrusted evidence rejected by AL-MIZAN (D).
- Use five distinct entity/slot pairs and 20 total live trials, with answer keys kept out of model prompts, one provider request per trial, persisted-memory reload, and per-case denominators.
- Add offline integration/scoring tests and a manually authorized Cerebras workflow. D tests provenance-gate behavior; it does not claim autonomous source-authenticity discovery. Live qualification remains pending.

## Unreleased — Unity semantic-memory snapshot persistence contract

- Add versioned, Unity-serializable snapshot DTOs plus `CaptureSnapshot()` / `FromSnapshot()` for the C# `SemanticMemoryStore`.
- Preserve active facts, bounded supersession history, provenance, confidence, conflict state, and competing evidence across host-managed save/reload.
- Reject unsupported versions, malformed records, duplicate keys, and inconsistent conflict metadata rather than silently accepting corrupted state.
- Keep durable file I/O host-owned; the runtime store performs no file or network access. Native C++ ABI and NPC action/planning behavior remain unchanged.
- Extend the portable .NET C# harness with snapshot round-trip, conflict restoration, and invalid-version rejection checks. Unity Editor/Play Mode validation remains separate.

## Unreleased — NPC Brain canonical fact lifecycle parity

- Expose the shared schema-driven canonical fact lifecycle through the Python NPCBrain API: remember, explicitly correct, retrieve by exact entity/slot, query registered slots, and conservatively extract registered facts from text.
- Preserve the active fact registry across Python NPCBrain episode resets and include it in the existing TII checkpoint save/restore path.
- Add NPC regression tests for persistence/reload, episode reset, correction history, conflicting assertions, unknown-slot abstention, and untrusted-source rejection.
- Keep Unity C# SemanticMemoryStore and Native C++ ABI unchanged in the Python parity change; Unity persistence is handled separately by a versioned snapshot contract.

## Unreleased — General canonical fact lifecycle and slot retrieval

- Move canonical field recognition and explicit fact extraction into an extensible `FACT_SCHEMA` registry with `register_fact_schema`; pet and archive fields are registry entries rather than field-specific branches in the lifecycle/query router.
- Add regression coverage proving a newly registered `project::project_name` field can be stored and queried without modifying lifecycle code.


- Generalize canonical fact storage from a pet-name-only record to (entity, slot, value) records with ACTIVE / SUPERSEDED lifecycle, source provenance, timestamps, and retained supersession history.
- Add an exact entity/slot retrieval path for supported canonical questions; canonical matches bypass the generic lexical relevance floor but still pass through AL-MIZAN evidence and provenance checks.
- Preserve the generic conversation-memory lexical fallback and its existing 0.35 threshold unchanged. A recognized but unstored slot abstains instead of falling through to a related canonical fact.
- Add offline regression coverage for long-paraphrased archive-code recall, AL-MIZAN acceptance, fact correction/supersession, unknown-slot negative control, and explicit-source extraction.
- Preserve the existing pet-name storage key and legacy records for backward compatibility. No Native C++ ABI changes.

## Unreleased — Agent Brain V4 retrieval diagnostics

- Add a read-only offline snapshot diagnostic reporting storage-file existence, expected-value presence, ranked retrieval candidates, lexical/semantic scores, and per-candidate gate decisions/reasons. The diagnostic uses a no-op model and does not alter memory, thresholds, retrieval behavior, or call a provider.
- Add deterministic tests for present and missing snapshots. The previous live pilot's temporary snapshot was not retained, so this tool cannot retroactively inspect that deleted state; a preserved or reconstructed offline snapshot is required.

## Unreleased — Agent Brain V4 offline evaluation core

- Preserve both exact/short and long/paraphrased persistence queries (five each); report them as separate strata rather than shortening away a retrieval weakness. Failures in the paraphrased stratum remain benchmark findings relevant to open Issue #80.
- Label fake-adapter validation explicitly as an offline smoke/wiring check, not scientific evidence of live model quality or prompt-injection resistance.
- Add hard total HTTP-request and conservative token-reservation budgets split equally between Agent Brain and raw-model conditions, per-request output caps, zero provider retries in V4 live mode, and immediate stop/denominator-preserving not-run rows after provider/network/quota errors.
- Record paired fairness controls: one shared model adapter/model ID, temperature, output cap, tool fixtures, and global budget for both conditions. No live provider run is claimed.
- Add a paired V4 live runner for Agent Brain versus raw-model control, including staged memory writes, unrelated turns, fresh-instance recall, deterministic tool handlers, provider usage capture, failure-preserving denominators, and an explicit `--confirm-live-run` gate. Its tests use fake adapters and make no provider calls.
- Harden V4 model-visible tool metadata so expected verification codes remain evaluator-only; add bidirectional Arabic/English retrieval cases and varied constrained-reasoning tasks.
- Add deterministic generation of 60 synthetic scenarios across six evaluation dimensions, with evaluator-only answer keys and separate memory setup/recall stages.
- Add offline prompt export and response scoring, including ordered tool-event checks, critical-failure markers, and explicit missing-response accounting.
- Add credential-free CI validation. This is an offline harness only; live model execution and comparative qualification remain pending.
- Add a stratified two-case live pilot selecting one exact/short and one long/paraphrased persistence query; mark partial runs as diagnostic probes and prohibit population-wide/statistical superiority claims.

## v2.0.0 — BURHAN identity migration (GitHub source release published 2026-12-18)

- Adopt **BURHAN — The Evidence Kernel** as the public project and Python distribution identity.
- Move the import package from `sentience` to `burhan`; no legacy `sentience` import shim is provided.
- Update Python examples, Truth Verifier regression imports, build scripts, and CI paths to use the renamed package.
- Preserve domain component names and native ABI identifiers where compatibility requires them, including NPCBrain, AgentBrain, and Covenant ABI.
- The GitHub source release is published. This does not imply PyPI publication, production certification, or completion of the separately tracked integration and rights-qualification gates.

## Unreleased — Agent Brain provider response normalization

- Normalize OpenAI-compatible native `tool_calls` and legacy `function_call` response envelopes when message text content is absent.
- Add regression coverage for native and legacy tool-call response shapes.
- Preserve explicit failure for responses containing neither text nor a usable tool call.

**Limitations:** Historical Cerebras schema failures have not yet been tied to these exact response shapes. The Agent Brain T03 empty-arguments issue remains under investigation; no live provider requests were made.

## Unreleased — Agent Brain v3 benchmark reliability fixes

- Include the exact required JSON arguments in each tool-use benchmark tool description, shared by the Agent Brain and raw-model conditions.
- Retry one empty provider completion once under the same bounded policy for both benchmark conditions; persistent empty responses remain recorded as failures.
- Add regression tests for the explicit tool contract and bounded retry behavior.

**Limitations:** The retry may issue one additional provider request when an empty completion occurs. It does not retry unrelated provider errors and does not remove failed trials from the denominator.

## Unreleased — Agent Brain v3 benchmark infrastructure

- Add a frozen 30-task paired evaluation dataset covering persistent memory, deterministic tool use, and self-contained reasoning.
- Add a live runner with isolated per-task stores, three repetitions by default, seeded ordering, per-task outcomes, and paired comparisons.
- Extend the OpenAI-compatible adapter to retain provider response metadata (response model identifier, usage, finish reason, request ID) where returned, while preserving its text-only callable contract.
- Add a manually dispatched Cerebras workflow gated by explicit live-run confirmation. No live v3 benchmark is claimed by this change.
- Report provider tokens and model identity only when returned; do not infer cost or server-confirmed model identity from requested settings.

**Limitations:** The 30 tasks are a fixed benchmark sample; repetitions are clustered within tasks and do not create independent task designs. The runner does not establish broad reasoning improvement, deception resistance, production readiness, or commercial value.

## v1.7.0 — Provenance-aware Runtime + Truth Verifier (synthetic validation; Week 6 pending)

- Add the shared `TruthVerifier` contract with `TRUE`, `FALSE`, and `UNKNOWN` verdicts, typed claims, and explicit evidence bundles.
- Add NPC (`cell_state`), Agent (`file_content`), and Robot (`cell_state` / `obstacle_present`) adapters. The verifier is opt-in and evaluates only the evidence supplied to it.
- Preserve fail-closed handling for insufficient confidence, missing or unsupported evidence, and ambiguous sequence ties according to each adapter's documented policy.
- Add the frozen Al-Mudarra'a synthetic adversarial evaluation: 400/400 exact expected-verdict matches and 7/7 scored subcases passing their predeclared gates; post-fix timing_attack.C returned UNKNOWN in 8/8 cases.
- Preserve the 30-case human review result (30/30 agreement with one reviewer's judgments); 370/400 cases were not human-reviewed.

**Limitations:** These results establish conformance on the frozen synthetic cases, not production accuracy or independent real-world truth. The 0.75 confidence floor is not a generally calibrated probability. Source authenticity and source reliability are not established by semantic verification. Week 6 runtime shadow evaluation and live GPT acceptance remain pending; live GPT CI was skipped because credentials were not configured.

## Unreleased

- Document the approved Discovery-first Truth Verifier contract: calibrated domain thresholds, independent reference labels for Comparison evaluation, and the conditional trust boundary of adapter-supplied EvidenceBundles; implementation remains a later phase.

- Add a report-only Provenance Shadow evaluation with 30 deterministic contract cases each for NPC and Agent, including valid, compromised-ancestor, unknown-ancestor, and broken-reference scenarios; publish its JSON report as a CI artifact.

- Run the deterministic embodied, ground-robot, and Agent Brain offline research-validation suites automatically on pull requests targeting `main`; keep optional MuJoCo and TestPyPI checks limited to manual dispatch.

- Add a frozen 30-seed Ambiguous Corridor pilot with partial observability, conservative A* frontier baseline, hidden source-reliability regimes, paired seed outputs, and predeclared failure-step handling. Source-only claims remain frontier evidence but never become traversable; source-calibration changes invalidate cached route rankings.
- Refine the corridor regression fixture to assert the observed route-choice difference rather than assuming a specific heap tie-break, and place the hidden hazard marker adjacent to an initially visible free approach cell.

- Separate source-trust calibration from trust-based route-risk ranking with a third native configuration flag; source-only claims remain non-traversable even at high trust. Add a deterministic corridor regression test proving trust can alter route ranking without changing the unknown-cell safety invariant.

- Robotics benchmark v1.1 work in progress: fail-closed handling for unknown/forgotten/low-confidence cells, a sparse non-consolidated obstacle cache with fail-closed capacity latch, independent map-memory and source-trust ablation flags, and a spoofed occupancy evaluation protocol with a D* Lite + Simple Trust baseline. Not yet qualified for merge or release.


- Add a preregistered, reproducible warehouse-grid robotics benchmark with A*, Dijkstra, D* Lite, native SENTIENCE comparison, paired seeds, raw JSONL, environment provenance, and explicit simulation-only limitations. Initial evaluation exposes dynamic-map failures and rejected moves; no superiority claim is made. Memory-only and Beta-Trust-only ablations remain blocked until isolated controls exist.


- Record the adopted commercial/product decisions: Unity's future MIT direction is conditional on verified rights and legal review; keep NPC Brain primary, Agent Brain preview, package products separately, scope services and support per engagement, and retain all release/provenance/SBOM gates.

- Refuse Unity package assembly when a tracked native plug-in is not replaced by an explicit fresh build artifact; add regression coverage for stale-binary rejection.
- Generate SPDX JSON inventory artifacts for the repository source tree and Unity package; document that optional transitive dependencies and license clearance remain separate review gates.
- Attach future Linux/Windows native build provenance (source commit, toolchain metadata, SHA-256, and ELF build ID where available) to CI artifacts; the historical checked-in Linux binary remains unprovenanced.
- Correct the commercial technical audit to distinguish the historical checked-in Linux binary from newly built CI package artifacts and record unresolved dependency, licensing, and release-channel evidence.

- Adopt the open-source + paid-services model; clarify the MIT/non-exclusive code boundary and prohibit paid proprietary software releases under the current decision.
- Align the commercial plan, rights audit, NPC Brain services offer, README, package description, and release manifest with the adopted model.
- Record Unity Editor/Play Mode completion as project-owner-reported, not independently audited CI evidence; built-player/platform qualification remains separate.
- Reduce redundant GitHub Actions work through concurrency cancellation and avoid duplicate feature-branch push and pull-request CI.
- Run native Linux/Windows build and package validation on pushes and pull requests targeting `main`.
- Correct the rights audit to reflect root MIT and Python package metadata separately from the Unity package's proprietary notice.
- Document outstanding chain-of-title, historical-license, native-binary provenance, SBOM, clean-machine validation, and legal-review gates.
- No product code, license grant, source header, or commercial release artifact is changed by the documentation update.
- Do not describe the entire public repository or Python distribution as closed-source, and do not treat this change as authorization for paid commercial distribution.

## Unreleased — first-user quickstart and package validation
- Add a dependency-free three-check local quickstart for deception feedback, temporal memory, and decision auditing.
- Add a Git-installable Python package preview and align release metadata to v1.5.2.
- Keep the release in validation until the full Python matrix and first-user workflow pass.

## Unreleased — source-trust drift detection and Spy diagnostic
- Add a domain-local consecutive-contradiction detector to the existing Beta source-trust model.
- After five consecutive verified contradictions following a posterior peak above 0.60, reset only that claim domain to alpha=0.1 and beta=5.0 while retaining cumulative observation count.
- Add deterministic tests for drift detection, four-observation recovery, and non-triggering short contradiction runs.
- Add a 100-seed Spy calibration and per-source state-trace workflow using the production trust path and NPCBrain decision selector.
- Keep the existing 0.45 decision threshold and Beta decay=0.85 unchanged.

## Unreleased — Consolidated humanoid simulation CI coverage
- Run the daily-life simulation regression suite whenever its test module is present, including the consolidated ground-robot PR.
- Run the optional MuJoCo physics suite on Python 3.12 whenever its test module is present, rather than relying on a historical PR number.

## Unreleased — Optional 3-D humanoid physics sandbox
- Add an optional MuJoCo-backed 3-D articulated-body scene with gravity, floor contact geometry, and a bounded fixed-step simulation API.
- Keep MuJoCo outside the dependency-free core through a dedicated `physics3d` extra; add finite-state, contact, bounded-step, and same-build replay checks.
- Explicitly scope validation to a simplified offline rigid-body sandbox; do not claim walking autonomy, calibrated biomechanics, hardware support, or human-robot safety.

## Unreleased — Humanoid Daily-Life Simulation v1
- Add an offline multi-room household task simulator with a 16-landmark humanoid kinematic proxy, moving simulated people, furniture, object pickup/place, and deterministic daily schedules.
- Add fail-closed host checks for stale perception, energy reserve, balance margin, room boundaries, furniture clearance, and human personal space.
- Add task lifecycle, replay digest, path/time metrics, and regression coverage.
- Explicitly classify the model as a 2-D task/kinematic proxy, not a validated 3-D humanoid physics model or real-world safety demonstration.

## Unreleased — Continuous Ground Robot Simulation v1
- Add a deterministic fixed-step 2-D differential-drive host simulator with bounded wheel dynamics, circular footprint collision checks, moving obstacles, and ray-cast LiDAR.
- Add explicit host safety gates for stale sensor frames, degraded LiDAR coverage, near obstacles, and battery reserve; expose observations through the Universal Embodied Adapter.
- Add stable state digests, deterministic replay, and long-run regression coverage.
- Explicitly classify the model as a simplified software simulator, not validated physical dynamics, real-world navigation, or safety certification.

## Unreleased — Universal Embodied Adapter v1
- Add a transport-neutral, bounded Observe/Decide/Feedback contract for simulated embodied agents; keep host validation and all actuation outside SENTIENCE.
- Add lifecycle, sequence, immediate stale-decision invalidation, immutable-payload, bounded-feedback, and payload-validation regression tests plus the adapter contract document.
- Add a deterministic offline grid-world host simulator with strict intent validation, obstacle/bounds rejection, replayable traces, and CI coverage.

## Unreleased — Bounded NPC semantic fact history
- Preserve prior evidence and source provenance when stronger observations replace a different value or corroborate the same value; distinguish corroborating history from superseded claims, and record successor source and step for superseded claims.
- Bound retained superseded history per entity/predicate while preserving the existing deterministic authority ordering and abstention on equal-authority independent conflicts.
- Add Unity EditMode regression coverage plus a standalone .NET harness that compiles and exercises the production C# store in CI; keep the native C ABI and Agent Brain memory lifecycle unchanged.

## Unreleased — Explicit bilingual fact-correction patterns
- Recognize additional subject-bound Arabic and English corrections for the existing pet-name fact lifecycle, including negated-old-value/replacement forms and explicit correct-name forms.
- Reject bare, subject-ambiguous correction phrases rather than silently changing the canonical value.
- Add regressions proving corrected values supersede prior evidence while preserving the prior value in history.

## Unreleased — Optional local multilingual embeddings for SENTIENCE chat
- Wire an optional sentence-transformers embedding callback into the local chat app using an existing local model directory.
- Load the encoder lazily with local-only resolution; never download model weights or require the optional package for the default lexical path.
- Preserve lexical fallback and diagnostics when the local model directory, package, or encoder is unavailable; add focused configuration and lazy-loading tests.

## Unreleased — Semantic claim-evidence verdicts and evaluation draft
- Add a strict four-verdict semantic relation contract (SUPPORTS, CONTRADICTS, UNRELATED, INSUFFICIENT) behind the existing claim-level evidence gate.
- Permit accepted only for SUPPORTS after AL-MIZAN metadata checks; reject CONTRADICTS/UNRELATED, return uncertain for INSUFFICIENT, and fail closed on missing or invalid checker output.
- Add an optional OpenAI-compatible LLM semantic-checker adapter that treats quotes as untrusted data and does not claim source authenticity or objective truth verification.
- Add a balanced 100-case bilingual evaluation draft (25 per verdict), structural regression tests, a runner gated on independent human review, and a review protocol; labels are pending and are not benchmark results.

## Unreleased — Explicit capability limit for claim verification
- Return `capability_limited` rather than `accepted` when evidence passes metadata checks but no semantic entailment checker is available.
- Add a regression case for a lexically similar quote that does not support the claim.
- Document that metadata acceptance is not semantic or factual verification.

## Unreleased — Claim verification MVP
- Add a fail-closed `verify(claim, evidence)` API that rejects claims without current, independently host-verified evidence bound to the exact claim.
- Preserve AL-MIZAN's existing evidence assessment API; add focused tests for missing/mismatched, unverified, superseded, low-confidence, and conflicting evidence.
- Document the trust boundary: the gate does not independently retrieve sources, prove authenticity, or establish objective truth.

## Unreleased — SENTIENCE for GPT local prototype
- Add a local-only chat UI that wraps an OpenAI-compatible language model with the existing UniversalAgentBrain and persistent TII memory.
- Add server-side provider selection for OpenRouter, Gemini's OpenAI-compatible endpoint, OpenAI, and a generic compatible endpoint; credentials remain in process environment and are never shipped to the browser.
- Isolate persisted memory by random browser session ID, expose memory-retrieval diagnostics, disable agent tools in the first prototype, and bind the HTTP server to localhost only.
- Add provider configuration tests, a four-case live acceptance harness, and a PR-specific OpenRouter acceptance gate for acknowledgement, restart persistence, session isolation, and Arabic-to-English recall.

## Unreleased — Isolated Godot GDExtension CI
- Move Godot GDExtension builds into a dedicated workflow scheduled weekly and manually dispatchable, with pull-request runs limited to Godot/native-core changes.
- Give the Godot build step a 30-minute timeout and serialize CMake compilation to reduce runner memory pressure; keep native-core and Unity checks in the regular cross-platform workflow.

## Unreleased — Canonical fact authority and versioned TII evidence
- Make FactLifecycle the sole authority for current fact values; retain each accepted version as a distinct TII evidence node.
- Mark superseded evidence nodes with successor IDs while preserving their original values and provenance; exclude historical fact nodes from current recall by exact evidence-node identity.
- Bind canonical recall candidate IDs to their exact TII evidence-node IDs so AL-MIZAN can resolve provenance and evaluate the supporting evidence.
- Add reverse-correction, old-node preservation, and latest-value-only recall regression tests.

## Unreleased — Conservative Agent Brain fact lifecycle
- Add provenance-aware storage for explicit user-authored cat-name facts, including confidence, timestamps, correction type, and superseded-value history.
- Integrate conservative Arabic/English extraction before memory recall; contrast/negation is not treated as a correction, and model output is never promoted to user facts.
- Add focused tests for Arabic negation, explicit corrections, conflicting assertions, persistence, recall, and instance isolation.
- Scope this initial implementation to a narrow pet-name fact key; no embedding or general semantic-retrieval capability is claimed.

## Unreleased — Windows and macOS native builds
- Add a CMake build for the native core (`sentience/core/native/CMakeLists.txt`) producing `sentience_core.dll` (Windows, static MSVC runtime), `libsentience_core.dylib` (macOS, universal arm64 + x86_64) and `libsentience_core.so` (Linux), exporting only the 19 C ABI functions. The Makefile stays the Linux/GCC path for `make test`.
- Make the C ABI consumer test portable to Windows (Win32 threads in place of pthreads) and include `<functional>`/`<cstdlib>` explicitly in the core for MSVC and libc++.
- Add the `Native core cross-platform builds` workflow: builds and tests the core on Ubuntu, Windows and macOS (C consumer test plus Python ctypes tests against each build), assembles a Unity package tarball with all three CI-built libraries, and builds the Godot GDExtension on each platform.
- Add `.meta` files for every Unity package asset, per-platform PluginImporter settings for the Linux, Windows and macOS libraries, and `scripts/unity_package.py` to check metas and assemble the package. Without metas Unity ignores package files installed from a git URL or tarball.
- Godot GDExtension: fix the initializer signatures and missing `GDE_EXPORT` include so it compiles against godot-cpp 4.3, default the platform suffix to the host, add macOS entries to `sentience_native.gdextension`, and keep Visual Studio/Xcode builds out of per-config subfolders.
- Add `httpx` and `scipy` to the `dev` extra so `pip install -e ".[dev]"` (used by the release workflow) runs the full test suite.
- Still open (not code changes): the proprietary core remains public in this repository and its history, and the rights/provenance audit (including the committed Linux binary) is unresolved.

## Unreleased — Enterprise evaluation packaging and rights audit
- Add a preliminary IP/license inventory with explicit ownership, binary-provenance, dependency, historical-distribution, and legal-review release blockers.
- Remove superseded archive pages, the transient audit log, and the obsolete draft commercial-license file from the working tree while preserving Git history; exclude historical/generated result artifacts from release packaging.
- Record that the private-core/public-SDK split remains a release blocker because proprietary source is still present in the public repository and its history.
- Add a five-minute local evaluator covering deception filtering, TII temporal history, and decision/execution audit records.
- Add `make release-eval` to compile the native C++17 library and create a manifest-backed public evaluation bundle; explicitly classify the bundle as Python-source evaluation material, not a binary-only commercial SDK.

## Unreleased — Full-world adversarial NPC scenario gate
- Add a deterministic mutable-world integration simulation covering conflicting witnesses, direct evidence correction, resource/cache priority, costly hazards, and a mid-episode navigation blockage.
- Run four fixed seeds and require goal completion, cache collection, zero hazard damage/collisions, resolved claims, and reproducible semantic traces.
- Explicitly scope the result to the Python NPCBrain and synthetic grid-world harness; it is not Unity runtime evidence or a commercial competitor benchmark.

## Unreleased — Maximum adversarial evidence stress gate
- Add deterministic 20,000-operation hostile evidence fuzzing with per-operation boundedness and trust invariants.
- Add duplicate-claim flooding, 4,096-claim eviction/expiry, exact replay, and 2,000-cell update-budget stress regressions.
- Add 32 interleaved NPCBrain instances × 256 ticks (8,192 total steps) to stress per-agent isolation under false reports, direct corrections, and blocked-motion pressure.
- Scope the gate to deterministic cognitive-core stress; do not present it as full game-level or competitor superiority evidence.

## Unreleased — TII Schema v3 logical time
- Replace wall-clock-dependent TII memory eviction and Agent Brain retrieval decay with persisted logical tick and sequence metadata.
- Require an explicit positive `ticks_per_game_day` for TIIEngine and NPCBrain; advance the NPC clock exactly once per `step()` or `step_cached_fast()` call.
- Introduce TII `schema_version=3` and NPCBrain `state_version=3`; reject v1/v2 snapshots rather than silently converting incompatible Unix timestamps.
- Keep Agent Brain Preview outside SR-2, with a documented 86400-ticks-per-game-day default and real-time approval timeouts.

## Unreleased — SENTIENCE SR-2 checkpoint continuation gate
- Add a SENTIENCE-only test for JSON checkpoint restoration into a fresh NPCBrain followed by an identical continuation suffix; compare serialized cognitive state and runtime subsystems without normalizing behavioral fields.
- Keep Thespis and Ghost SR-2 blocked until SENTIENCE passes this gate.

## Unreleased — Comparative benchmark guard positive validation\n- Add a live loopback mock-Ollama/httpx positive test proving Python network guard rejection; extend strace auditing to openat and execve, rejecting common model-weight files and child execs.\n\n## Unreleased\n- Hardened comparative benchmark offline isolation against localhost listeners, raw network syscalls, and local model runtimes; added mandatory model-call assertions and pre-registered liar-behavior criteria.\n\n## Unreleased — Head-to-head scope and offline audit hardening
- Reclassify Ghost / GhoCentric CMI as an epistemic state layer, not a standalone NPC decision engine; host-score action selection is reported only as protocol-level replay.
- Expand the comparison to eight measurement dimensions, with State Replay split into SR-1 sequence replay and SR-2 restore-and-continue, yielding nine separately reported results.
- Add latency, memory footprint, scalability, and Unity integration-time definitions with explicit non-comparable and out-of-scope handling.
- Extend offline guards to block subprocess creation and process replacement APIs; run CI under a Linux network namespace with strace auditing and a ctypes/libc syscall-detection self-test.
- Keep competitor adapters and head-to-head experiments out of scope until the protocol and CI foundation are validated.

## Unreleased — Three-engine head-to-head foundation
- Document a neutral field mapping and measurement-availability audit for SENTIENCE, Thespis, and GhoCentric CMI; explicitly mark non-equivalent fields out of scope.
- Define separate Liar-behavior, state-replay, decision-replay, and cross-platform-parity report rows, with Ghost host-score action replay labelled separately from native NPC decision quality.
- Add a fail-closed Python socket/DNS guard and regression tests so swallowed network exceptions still fail an offline benchmark.

## Unreleased — Agent Brain focused validation

- Make the default `make test` target run the Agent Brain-focused suite only.
- Preserve the full legacy Python and native/NPC validation behind the explicit `make test-npc-all` target.
- Remove NPC/game-scale and head-to-head adapter checks from the default Agent Brain CI path; retain package build and release-install checks.


## Unreleased — Agent Brain V4 audit hardening
- Preserve strict exact-match scoring while adding conservative normalized matching with explicit rejection reasons for negation and conflicting codes.
- Reconcile per-request token reservations only when provider usage is available; failed and unmetered calls are not refunded.
- Record request-attempt states and synthetic retrieved-memory diagnostics in benchmark reports.
- Add offline regression tests for scoring, budget reconciliation, and attempt auditing.


## Unreleased — Cerebras response diagnostics

- Classify empty provider responses as `truncated_by_length`, `refusal`, `empty_response`, or `malformed_payload` instead of collapsing them into a generic adapter error.
- Persist sanitized response metadata (finish reason, message keys, token usage, and reasoning/refusal presence) without storing reasoning text or raw provider payloads.
- Raise the causal-memory pilot per-request output cap to 512 tokens while retaining the 15,000-token total budget and 20-request hard cap.
- Add offline regression coverage for response classification and audit metadata.


## Unreleased — Discovery Core live Cerebras interpretation pilot

- Add a bounded, manually triggered Cerebras evaluation comparing model-only judgments with judgments assisted by Discovery Core's structured expression and untouched holdout metrics.
- Evaluate six deterministic synthetic noise/outlier regimes using hidden clean-function and holdout scoring; report accuracy, paired outcomes, causal overclaims, latency, and provider usage.
- Cap the pilot at 12 provider requests, 15,000 conservatively reserved tokens, and 160 output tokens per request; keep API credentials in Actions secrets.
- Add offline fake-adapter tests while explicitly distinguishing harness validation from live-model quality evidence.

## Unreleased — Agent Brain to NPC Brain canonical fact handoff contract

- Add public-API integration tests for host-mediated transfer of explicit, user-authored canonical facts from UniversalAgentBrain to NPCBrain.
- Verify NPC exact-slot retrieval, correction/supersession history, and fact persistence across episode reset.
- Verify model-generated responses are not promoted into NPC canonical facts.
- Scope: validates the host-side handoff contract only; it does not add automatic synchronization or establish Unity/game runtime integration.
