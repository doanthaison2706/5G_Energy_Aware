"""Control-step and episode KPI aggregation from physics-step samples."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from energy5g_sim.scenario.config import ScenarioConfig
from energy5g_sim.state import Mode


@dataclass(frozen=True)
class KpiRaw:
    drop_a: int
    drop_b: int
    drop_c: int
    ho_ok: int
    ho_fail: int
    ho_forced_ok: int
    n_ue: int
    n_connected_mean: float
    latency_mean_ms: float
    latency_p95_ms: float
    cpu_max_pct: float
    u_max_ratio: float
    n_cpu_over: int
    n_prb_over: int
    n_clipped: int
    energy_kwh: float
    power_mean_w: float


@dataclass(frozen=True)
class KpiRawEpisode(KpiRaw):
    """Episode totals; latency statistics use every serving UE-step sample."""


class KpiAccumulator:
    def __init__(self, n_ue: int, cfg: ScenarioConfig) -> None:
        self._n_ue = int(n_ue)
        self._cfg = cfg
        self._reset()

    def _reset(self) -> None:
        self._drops = {"a": 0, "b": 0, "c": 0}
        self._ho_ok = self._ho_fail = self._ho_forced_ok = 0
        self._n_connected = 0
        self._steps = 0
        self._latency_samples: list[NDArray[np.float64]] = []
        self._cpu_max = np.nan
        self._u_max = np.nan
        self._n_cpu_over = self._n_prb_over = self._n_clipped = 0
        self._energy_kwh = self._power_sum_w = 0.0

    def add_step(
        self,
        events: list[dict],
        latency_ms: ArrayLike,
        cpu_pct: ArrayLike,
        u_ratio: ArrayLike,
        mode: ArrayLike,
        power_w: ArrayLike,
        energy_kwh: float,
        connected: int,
        n_clipped: int = 0,
    ) -> None:
        for event in events:
            if event["ev"] == "drop":
                self._drops[event["kind"]] += 1
            elif event["ev"] == "handover":
                if event["ok"] and event["forced"]:
                    self._ho_forced_ok += 1
                elif event["ok"]:
                    self._ho_ok += 1
                else:
                    self._ho_fail += 1

        samples = np.asarray(latency_ms, dtype=np.float64)
        samples = samples[np.isfinite(samples)]
        if samples.size:
            self._latency_samples.append(samples.copy())
        modes = np.asarray(mode)
        on = modes == Mode.on
        cpu = np.asarray(cpu_pct, dtype=np.float64)
        utilization = np.asarray(u_ratio, dtype=np.float64)
        if np.any(on):
            cpu_max = float(np.max(cpu[on]))
            u_max = float(np.max(utilization[on]))
            self._cpu_max = cpu_max if np.isnan(self._cpu_max) else max(self._cpu_max, cpu_max)
            self._u_max = u_max if np.isnan(self._u_max) else max(self._u_max, u_max)
            self._n_cpu_over += int(np.count_nonzero(cpu[on] >= self._cfg.cpu_threshold_pct))
            self._n_prb_over += int(
                np.count_nonzero(100.0 * utilization[on] >= self._cfg.prb_threshold_pct)
            )

        self._n_connected += int(connected)
        self._steps += 1
        self._n_clipped += int(n_clipped)
        self._energy_kwh += float(energy_kwh)
        self._power_sum_w += float(np.sum(power_w, dtype=np.float64))

    def latency_samples_ms(self) -> NDArray[np.float64]:
        return (
            np.concatenate(self._latency_samples)
            if self._latency_samples
            else np.empty(0, dtype=np.float64)
        )

    def result(self, *, episode: bool = False) -> KpiRaw | KpiRawEpisode:
        samples = self.latency_samples_ms()
        if samples.size:
            latency_mean = float(np.mean(samples, dtype=np.float64))
            latency_p95 = float(np.percentile(samples, 95, method="linear"))
        else:
            latency_mean = latency_p95 = float("nan")
        result_type = KpiRawEpisode if episode else KpiRaw
        return result_type(
            drop_a=self._drops["a"],
            drop_b=self._drops["b"],
            drop_c=self._drops["c"],
            ho_ok=self._ho_ok,
            ho_fail=self._ho_fail,
            ho_forced_ok=self._ho_forced_ok,
            n_ue=self._n_ue,
            n_connected_mean=(self._n_connected / self._steps if self._steps else float("nan")),
            latency_mean_ms=latency_mean,
            latency_p95_ms=latency_p95,
            cpu_max_pct=float(self._cpu_max),
            u_max_ratio=float(self._u_max),
            n_cpu_over=self._n_cpu_over,
            n_prb_over=self._n_prb_over,
            n_clipped=self._n_clipped,
            energy_kwh=self._energy_kwh,
            power_mean_w=(self._power_sum_w / self._steps if self._steps else float("nan")),
        )
