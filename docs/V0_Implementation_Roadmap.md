# V0 Implementation Roadmap
## Predictive Energy-aware Reinforcement Learning for Sustainable 5G Base Station Operation

### Document Status
Version: 1.0

Phase: V0 Reactive Baseline

Purpose: Define the engineering milestones required to build, validate, and evaluate the first reactive reinforcement learning baseline before introducing traffic forecasting capabilities.

# 1. Objective

The objective of V0 is to establish a reliable reactive reinforcement learning baseline for energy-aware 5G base station operation.

The agent operates solely on the current network state without access to future traffic information.

This version serves as:

- A simulator validation platform.
- A baseline for comparison against predictive approaches.
- A foundation for V1 (Oracle Forecast) and V2 (Learned Forecast).

# 2. V0 Scope

### Included

- Indoor Hotspot scenario.
- Traffic generation.
- Mobility modeling.
- Radio/network performance modeling.
- Energy consumption modeling.
- Reward design.
- Gymnasium environment.
- Reactive PPO baseline.
- Performance evaluation.

### Excluded

- Traffic forecasting.
- Oracle Forecast state.
- Learned forecasting models.
- Dynamic electricity pricing.
- Carbon intensity optimization.

# 3. Milestone Structure

The implementation process is divided into ten engineering milestones.

# M0 — Repository Foundation

## Objective

Establish a clean and maintainable project structure.

## Deliverables

- Git repository initialized.
- Documentation structure created.
- Source code structure created.
- Scenario configuration directory established.
- Development scripts prepared.

## Completion Criteria

- Repository successfully pushed to GitHub.
- Development environment operational.
- Import paths validated.

# M1 — Scenario Configuration Layer

## Objective

Create a single source of truth for simulator parameters.

## Deliverables

- Indoor Hotspot scenario configuration.
- Scenario loader.
- Unit normalization layer.

## Validation

- Scenario loads successfully.
- Physical parameters are not duplicated elsewhere.
- Configuration values are accessible by all simulator modules.

## Notes

The scenario configuration file shall be the authoritative source for:

- Network topology.
- User distribution.
- Traffic parameters.
- Power parameters.
- QoS thresholds.

# M2 — Core Simulator Models

## Objective

Implement independent simulator components.

## Components

### Traffic Generator

Responsibilities:

- Generate complete episode traffic series.
- Support future forecast extraction.
- Avoid on-the-fly traffic generation.

### Mobility Model

Responsibilities:

- Simulate user movement.
- Produce mobility events.

### Radio / Network Model

Responsibilities:

- Compute RSRP.
- Compute SINR.
- Compute Capacity.
- Compute PRB Usage.
- Compute CPU Usage.
- Compute Latency.
- Compute Drop Call Risk.

### Energy Model

Responsibilities:

- Compute energy consumption.
- Compute baseline energy.
- Compute energy savings.

### Action Mapping

Responsibilities:

- Encode actions.
- Decode actions.
- Maintain a 33-action discrete space.

## Validation

- Each module operates independently.
- No NaN or infinite values.
- Outputs remain within expected ranges.

# M3 — Simulator Integration Smoke Test

## Objective

Verify that all simulator modules operate together correctly.

## Pipeline

Scenario Configuration

→ Traffic Generator

→ Mobility Model

→ Radio Model

→ Energy Model

→ Action Mapping

→ Logging

## Validation

- Full episode executes successfully.
- No runtime exceptions.
- Network and energy metrics remain stable.
- Physical relationships behave as expected.

Examples:

- Increased traffic increases PRB usage.
- Increased traffic increases latency.
- Increased transmit power increases energy consumption.

# M4 — Reward Function Design

## Objective

Implement the optimization objective used by the RL agent.

## Reward Definition

Reward = Energy Saving

− QoS Penalty

− Switching Penalty

## Components

### Energy Saving

Encourages lower energy consumption.

### QoS Penalty

Penalizes service degradation.

### Switching Penalty

Discourages excessive configuration changes.

## Validation

Expected behaviour:

- Efficient operation produces positive rewards.
- Severe QoS degradation produces negative rewards.
- Excessive switching reduces rewards.

# M5 — Simulator Control Loop

## Objective

Create a complete simulation loop before RL integration.

## Responsibilities

- Execute timestep progression.
- Update network state.
- Update energy state.
- Compute rewards.
- Track previous actions.

## Validation

- Full episode execution.
- Stable reward generation.
- Consistent state transitions.

# M6 — Gymnasium Environment

## Objective

Expose the simulator through the Gymnasium API.

## Interface

### reset()

Initialize environment state.

### step(action)

Execute one simulation step.

### observation_space

Define observation dimensions.

### action_space

Define the 33-action discrete space.

## Validation

- Environment passes manual sanity checks.
- Random actions execute without failure.
- Observation dimensions remain consistent.

# M7 — Environment Validation

## Objective

Validate RL-facing behavior.

## Tests

- Random policy execution.
- Multi-episode execution.
- Observation validation.
- Reward validation.

## Validation

- No crashes.
- No invalid observations.
- No invalid rewards.

# M8 — Static Baseline Policies

## Objective

Establish non-learning baselines.

## Policies

### Performance Mode

Always maximize performance.

### Balanced Mode

Always operate in balanced mode.

### Green Mode

Always prioritize energy savings.

### Rule-Based Policy

Traffic-aware heuristic control.

## Validation

Generate baseline metrics for later comparison.

# M9 — Reactive RL Training

## Objective

Train the V0 reactive reinforcement learning agent.

## Algorithm

Proximal Policy Optimization (PPO)

## Inputs

Current state only:

- Network State
- Energy State
- Previous Action

## Validation

- Stable training.
- Successful checkpoint generation.
- Reward improvement over time.

# M10 — V0 Evaluation

## Objective

Evaluate the reactive baseline against static policies.

## Metrics

### Energy Metrics

- Average Energy Consumption
- Average Energy Saving

### QoS Metrics

- Latency
- Drop Call Risk
- QoS Violation Rate

### RL Metrics

- Episode Reward
- Policy Stability
- Switching Frequency

## Expected Outcome

Establish a validated reactive RL baseline for future comparison with:

- V1: Oracle Forecast Agent
- V2: Learned Forecast Agent

# Success Criteria

V0 is considered complete when:

1. The simulator executes stable episodes.
2. The Gymnasium environment is fully operational.
3. PPO training completes successfully.
4. Reactive RL outperforms at least one static baseline.
5. Evaluation metrics are reproducible and documented.

# Next Phase

After successful completion of V0:

V1 will introduce Oracle Forecast information into the observation space to evaluate the impact of perfect future traffic knowledge on energy-aware control decisions.