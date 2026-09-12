# Telecom Core Source and Assumption Registry

This registry pins the provenance of transition and KPI rules for core release
`p0-delay-v1`.  An entry describes evidence, not a claim of full parity with
the Viettel simulator or a 3GPP-compliant end-to-end RAN.

| Component | Source kind | Source | Release / clause | Scenario scope | Rationale | Validation | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `control_timing_one_step_delay` | challenge_evidence | `docs/viettel_simulator_analysis_updated.md`, sections 7 and 12 | Reverse-engineered timestep ordering | All V0 scenarios | KPI/energy are evaluated before Tx-power update, so a request at `t` is effective at `t+1` | `test_step_queues_action_then_applies_it_on_next_transition` | implemented |
| `core_control_boundary` | project_assumption | V0 control contract and `CoreControl` dataclass | `V0_P0`, core API boundary | All V0 scenarios | Telecom Core consumes a validated power ratio plus the temporary V0 energy profile; Gymnasium quantization stays outside the core | `test_step_rejects_raw_discrete_action_index`, `test_simulator_does_not_expose_discrete_action_mapping` | implemented |
| `wrapper_action_trace` | project_assumption | Gymnasium/evaluation adapter contract | `V0_P0`, experiment metadata | All V0 scenarios | Requested/applied discrete indices are experiment provenance and are attached after the core returns domain-control metrics | Gymnasium wrapper and baseline/evaluation rollout tests | implemented |
| `v0_power_ratio_control` | project_assumption | V0 action contract | N/A | All V0 scenarios | A global power ratio is the temporary core control while per-cell control is not yet modeled | action mapping and Gym wrapper tests | implemented |
| `v0_energy_profile` | project_assumption | V0 energy model | N/A | All V0 scenarios | Retained solely for V0 experiment compatibility; it is not a vendor operation mode | energy ordering test | implemented; remove in P1.5 |
| `indoor_hotspot_radio_energy_proxies` | project_assumption | `docs/Environment_spec.md` | V0 formulas | Indoor Hotspot | Controlled trade-off for initial RL validation, not a calibrated RAN claim | core monotonicity and readiness tests | implemented |
| `scenario_identity` | project_assumption | Scenario JSON contract | N/A | All shipped scenarios | Scenario IDs must be immutable and unique for reproducible artifacts | all-scenario loader/reset/step test | implemented |

## Release pinning rule

Trong khi Telecom Core còn được refactor, artifact AI chỉ được giữ như legacy
evidence và không được dùng để so sánh với core đang thay đổi. Sau khi core
được đóng băng để khởi động lại AI/evaluation, mọi artifact mới phải record:
`telecom_core_version`, scenario ID và source file revision, configuration,
seed, dependency lock, và training/evaluation protocol. Report tạo từ
workspace dirty chỉ là local evidence; `source_dirty` phải là `false` trước
khi đóng băng artifact chính thức. Results from pre-delay
V0 (`version="V0"`) and this release (`version="V0_P0"`, core
`p0-delay-v1`) are not directly comparable.
