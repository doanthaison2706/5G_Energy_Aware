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
- Static and rule-based baselines.
- M9.1 tiny PPO pipeline.
- M9.2 complete: tuning, five independent final seeds, and an official PPO
  checkpoint ready for M10.
- M10 readiness framework for baseline and fixed-action evaluation.

### In Progress

- Viettel-like core alignment and documentation.

### Planned Within V0

- Official M10 Reactive PPO versus baseline evaluation.
- Additional scenario validation before claiming multi-scenario support.
- Staged serving-cell, association, disconnect/reconnect, and handover
  behavior.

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

M9.1 and M9.2 are complete. The accepted PPO handoff for M10 is
`artifacts/m9_2/20260806T061326Z_bb83e24c/official_model.zip` together with
`official_vec_normalize.pkl`. See
[`docs/M9_Completion_Summary.md`](docs/M9_Completion_Summary.md) for the
checkpoint, validation evidence, runtime requirements, and retraining rules.

### Test Suite

```bash
pytest -v
```
