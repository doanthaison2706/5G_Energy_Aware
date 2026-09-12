# 5G Energy Aware

Python/Gymnasium reimplementation of Viettel-like core behavior
reverse-engineered from the Viettel Energy Saving Challenge, with an
independent AI research layer for energy-aware network operation.

This project is not a toy simulator invented from scratch and is not a direct
wrapper around Viettel's simulator. The current V0 is a controlled validation
phase, not the final simulator.

## Three Layers

1. **Viettel-like Telecom Core Reimplementation**
2. **Python/Gymnasium Engineering Platform**
3. **AI Research Extension:** Reactive RL, Oracle Forecast, Learned Forecast

## Current Status

Indoor Hotspot is the controlled first scenario.

### Implemented

- V0 simulator core, reward, and Gymnasium environment.
- Discrete 33-action power/mode abstraction.
- Telecom Core P0 contract (`p0-delay-v1`): validated `CoreControl` boundary,
  one-step pending-action timing, unique scenario IDs, and reproducible
  experiment metadata.
- Static and rule-based baselines.
- M9.1 tiny PPO pipeline.
- M9.2 pipeline complete on the pre-P0 core; its checkpoint is retained as
  legacy evidence and is not an accepted M10 checkpoint for `p0-delay-v1`.
- M10 readiness framework for baseline and fixed-action evaluation.

### P0 Telecom Core Status

P0 is complete for the current V0 core. The Telecom Core receives domain-level
`CoreControl`; `Discrete(33)` remains only in the Gymnasium/evaluation wrapper.
The eight shipped scenario profiles have unique IDs and pass load/reset/step
smoke validation. P0 does not claim persistent association, reconnect, or
handover behavior.

### Planned Within V0

- Official M10 Reactive PPO versus baseline evaluation.
- Additional scenario validation before claiming multi-scenario support.
- P1 serving-cell, association, disconnect/reconnect, and handover behavior.

V0 is not complete. Oracle Forecast, Learned Forecast, validated
multi-scenario evaluation, and broad RAN realism are not implemented.

See [docs/README.md](docs/README.md) for the canonical documentation order and
claim rules.

## Development Workflow

### Local Debug

```bash
python3 scripts/debug_v0.py
```

### Static Baselines

```bash
python3 scripts/run_static_baselines.py
```

### M10 Evaluation Readiness

```bash
python3 scripts/evaluate_m10.py
```

This evaluates baselines and fixed actions only. It does not run M9.2 or
complete the official PPO comparison.

### M9 PPO Status

M9.1 and M9.2 artifacts were produced on the pre-P0 immediate-action core.
They are retained at `artifacts/legacy_pre_p0/` for historical trace only and
are not an accepted handoff for the current Telecom Core. Retraining on
`p0-delay-v1` is required before the official PPO/M10 comparison. See
[`docs/M9_Completion_Summary.md`](docs/M9_Completion_Summary.md) for the
legacy checkpoint and its limits.

### Test Suite

```bash
pytest -v
```
