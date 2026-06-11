# Predictive Energy-aware Reinforcement Learning for Sustainable 5G Base Station Operation

Research project exploring energy-efficient 5G BTS operation using Reinforcement Learning.

## Current Status

V0 Reactive Baseline

### Implemented

- Scenario Configuration
- Traffic Generator
- Mobility Model
- Radio Model
- Energy Model
- Action Mapping
- Reward Function
- Simulator Control Loop
- Gymnasium Environment
- Environment Validation
- Smoke Test

### Roadmap

- Static Baseline Policies
- PPO Baseline
- Oracle Forecast
- Predictive RL

## Development Workflow

Use `scripts/` for operational scripts, smoke runs, quick debug reports, and
experiments. Use `tests/` for regression tests that should run in CI.

### Local Debug

```bash
python3 scripts/debug_v0.py
```

### Static Baselines

```bash
python3 scripts/run_static_baselines.py
```

Runs the M8 performance, balanced, green, and traffic-aware rule-based
baselines for later RL comparison.

### M9.1 Tiny PPO Pipeline

```bash
python3 scripts/smoke_train_m9_1.py
```

Runs a CPU-only tiny PPO smoke-train to verify the M9.1 training pipeline,
artifact generation, checkpoint loading, and inference. This command is capped
at 256 timesteps and must not be used to evaluate model quality. Full training
belongs to M9.2 and must run on a remote training machine.

### M9.2 Full PPO Training

Validate and inspect the calibration configuration without starting training:

```bash
python3 scripts/train_m9_2.py
```

On the remote training machine, explicitly start the full calibration run:

```bash
python3 scripts/train_m9_2.py --confirm-full-training
```

The runner writes episode metrics, fixed-seed evaluation metrics, paired
checkpoints, best artifacts, and final artifacts under `artifacts/m9_2/`. It
never resumes an existing run automatically.

### Test Suite

```bash
pytest -v
```

GitHub Actions runs the pytest suite automatically on every push and pull
request.
