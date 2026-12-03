"""Count sample KPIs at the public scheduling boundary."""

import numpy as np
from numpy.typing import ArrayLike

from energy5g_sim.scheduling import ScheduleResult, schedule


class CountingScheduler:
    def __init__(self) -> None:
        self.physics_steps = 0
        self.latency_samples = 0
        self.latency_cap_samples = 0
        self.eta_zero_samples = 0

    def schedule(
        self,
        serving: ArrayLike,
        mode: ArrayLike,
        demand_bps: ArrayLike,
        eta: ArrayLike,
        backlog_bit: ArrayLike,
        n_rb: int,
        scs_khz: float,
        physics_step_s: float,
        latency_base_ms: float,
        latency_cap_ms: float,
    ) -> ScheduleResult:
        result = schedule(
            serving,
            mode,
            demand_bps,
            eta,
            backlog_bit,
            n_rb,
            scs_khz,
            physics_step_s,
            latency_base_ms,
            latency_cap_ms,
        )
        self.physics_steps += 1
        self.latency_samples += np.count_nonzero(np.isfinite(result.latency_ms))
        self.latency_cap_samples += np.count_nonzero(result.latency_ms == latency_cap_ms)
        self.eta_zero_samples += np.count_nonzero(
            (np.asarray(serving) >= 0) & (np.asarray(eta) == 0.0)
        )
        return result
