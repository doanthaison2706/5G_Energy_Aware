"""Indoor simulation core and its in-memory control-step API."""

from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from logging import getLogger
from typing import Protocol, cast

import numpy as np
from numpy.random import Generator
from numpy.typing import NDArray

from energy5g_sim import connectivity, energy, mobility, scheduling
from energy5g_sim.engine.design import MedianLossChannel, design_rate
from energy5g_sim.engine.kpi import KpiAccumulator, KpiRaw, KpiRawEpisode
from energy5g_sim.kernel.errors import ConfigError, CoreInvariantError
from energy5g_sim.kernel.rng import make_streams
from energy5g_sim.link import rsrp_from_loss, sinr_matrix, spectral_eff
from energy5g_sim.propagation import InHOfficeChannel, place_cells
from energy5g_sim.scenario.config import ScenarioConfig
from energy5g_sim.state import F64Array, I8Array, I32Array, CellState, Mode, UEState


@contextmanager
def _report_invariant_failure(physics_step: int) -> Iterator[None]:
    try:
        yield
    except CoreInvariantError as error:
        getLogger(__name__).error("Physics step %d: %s", physics_step, error)
        raise


class ChannelModel(MedianLossChannel, Protocol):
    def reset(self, cfg: ScenarioConfig, rngs: Mapping[str, Sequence[Generator]]) -> None: ...

    def loss_db(self, cell_pos_m: F64Array, ue_pos_m: F64Array
                ) -> tuple[F64Array, NDArray[np.bool_]]: ...


class MobilityModel(Protocol):
    place_ues: Callable[..., tuple[F64Array, F64Array]]
    move_ues: Callable[..., tuple[F64Array, F64Array]]


class ConnectivityModel(Protocol):
    connection_step: Callable[..., connectivity.ConnectionResult]


class Scheduler(Protocol):
    schedule: Callable[..., scheduling.ScheduleResult]


class EnergyModel(Protocol):
    init_cells: Callable[[ScenarioConfig], CellState]
    apply_control: Callable[..., tuple[NDArray[np.bool_], list[dict]]]
    cpu: Callable[[F64Array, I32Array, I8Array, ScenarioConfig], F64Array]
    power: Callable[[I8Array, F64Array, ScenarioConfig], F64Array]
    tick_wake: Callable[..., list[dict]]


@dataclass(frozen=True)
class CoreControl:
    sleep: NDArray[np.bool_]
    tx_dbm: F64Array


@dataclass(frozen=True)
class Observation:
    cell_mode: I8Array
    cell_tx_dbm: F64Array
    cell_n_ue: I32Array
    cell_u_ratio: F64Array
    cell_cpu_pct: F64Array
    cell_p_w: F64Array
    sim_time_s: float
    energy_kwh: float
    power_w: float
    n_connected: int
    latency_mean_ms: float


@dataclass(frozen=True)
class StepResult:
    obs: Observation
    kpi: KpiRaw
    terminated: bool
    truncated: bool
    events: list[dict]
    info: dict


class Core:
    def __init__(
        self,
        *,
        channel: ChannelModel | None = None,
        mobility_model: MobilityModel = mobility,
        connectivity_model: ConnectivityModel = connectivity,
        scheduler: Scheduler = scheduling,
        energy_model: EnergyModel = energy,
    ) -> None:
        self._channel_override = channel
        self._mobility = mobility_model
        self._connectivity = connectivity_model
        self._scheduler = scheduler
        self._energy = energy_model
        self._cfg: ScenarioConfig | None = None

    def reset(self, cfg: ScenarioConfig, seed: int) -> Observation:
        w_out, _, _ = connectivity.rlf_step_counts(cfg.physics_step_s)
        steps_per_control = round(cfg.control_step_s / cfg.physics_step_s)
        episode_steps = round(cfg.episode_length_s / cfg.physics_step_s)
        if steps_per_control < 1 or episode_steps < 1:
            raise ConfigError("control step and episode must contain a physics step")

        cell_pos = place_cells(cfg)
        n_cell = len(cell_pos)
        streams = make_streams(seed, n_cell)
        rngs = {
            "field_los": streams.field_los,
            "field_sf_los": streams.field_sf_los,
            "field_sf_nlos": streams.field_sf_nlos,
        }
        with _report_invariant_failure(0):
            channel = self._channel_override
            if channel is None:
                channel = InHOfficeChannel(cfg)
                _, rate = design_rate(cfg, channel)
                channel.reset(cfg, rngs)
            else:
                channel.reset(cfg, rngs)
                _, rate = design_rate(cfg, channel)
            load_index = streams.load_level.integers(0, len(cfg.load_profile_ratios))
            demand_bps = rate * cfg.traffic_scale * cfg.load_profile_ratios[load_index]
            pos, heading = self._mobility.place_ues(cfg, streams.ue_pos, streams.ue_heading)
            cell = self._energy.init_cells(cfg)
            cell.pos_m[:] = cell_pos
            rsrp, sinr = self._radio(cfg, channel, cell, pos)
        n_ue = len(pos)
        rows = np.arange(n_ue)
        threshold = -174 + 10 * np.log10(cfg.scs_khz * 1000) + cfg.nf_db + cfg.sinr_min_db
        best = np.argmax(rsrp, axis=1)
        connected = rsrp[rows, best] >= threshold
        serving = np.where(connected, best, -1).astype(np.int32)
        ue = UEState(
            pos_m=pos,
            heading_rad=heading,
            serving=serving,
            rsrp_dbm=rsrp,
            sinr_db=np.where(connected, sinr[rows, best], np.nan),
            sinr_hist_db=np.zeros((n_ue, w_out), dtype=np.float64),
            hist_len=np.zeros(n_ue, dtype=np.int32),
            ttt_cnt=np.full((n_ue, n_cell), -1, dtype=np.int32),
            n310_cnt=np.zeros(n_ue, dtype=np.int32),
            n311_cnt=np.zeros(n_ue, dtype=np.int32),
            t310_step=np.full(n_ue, -1, dtype=np.int32),
            demand_bps=np.where(connected, demand_bps, 0.0),
            served_bps=np.zeros(n_ue, dtype=np.float64),
            backlog_bit=np.zeros(n_ue, dtype=np.float64),
            prb_alloc=np.zeros(n_ue, dtype=np.float64),
            latency_ms=np.full(n_ue, np.nan, dtype=np.float64),
        )
        cell.n_ue = np.bincount(serving[connected], minlength=n_cell).astype(np.int32)
        cell.cpu_pct = self._energy.cpu(cell.u_ratio, cell.n_ue, cell.mode, cfg)

        self._cfg = cfg
        self._channel = channel
        self._cell, self._ue = cell, ue
        self._demand_bps = demand_bps
        self._steps_per_control, self._episode_steps = steps_per_control, episode_steps
        self._step = self._control_index = 0
        self._energy_kwh = 0.0
        self._sampled_mode = cell.mode.copy()
        self._last_drop = np.zeros(n_ue, dtype=np.bool_)
        self._episode_kpi = KpiAccumulator(n_ue, cfg)
        self._last_kpi = self._episode_kpi.result()
        return self._observe(cfg)

    def step(self, control: CoreControl) -> StepResult:
        cfg = self._require_reset()
        if self._step >= self._episode_steps:
            raise RuntimeError("episode is truncated; call reset")
        control = self._validate_control(control)
        with _report_invariant_failure(self._step + 1):
            newly_sleeping, events = self._energy.apply_control(
                control, self._cell, cfg, self._step + 1
            )
        clipped = np.zeros(len(self._cell.mode), dtype=np.bool_)
        for event in events:
            if event["ev"] == "clip":
                clipped[event["cell"]] = True
        n_clipped = int(np.count_nonzero(clipped))
        kpi = KpiAccumulator(len(self._ue.serving), cfg)
        stop = min(self._step + self._steps_per_control, self._episode_steps)
        for step in range(self._step + 1, stop + 1):
            with _report_invariant_failure(step):
                phase_events, energy_kwh, connected = self._physics(cfg, step, newly_sleeping)
            cell, ue = self._cell, self._ue
            args = (
                phase_events, ue.latency_ms, cell.cpu_pct, cell.u_ratio, cell.mode,
                cell.p_w, energy_kwh, connected, n_clipped,
            )
            kpi.add_step(*args)
            self._episode_kpi.add_step(*args)
            events.extend(phase_events)
            if step == stop:
                self._sampled_mode = cell.mode.copy()
                self._last_drop.fill(False)
                for event in phase_events:
                    if event["ev"] == "drop":
                        self._last_drop[event["ue"]] = True
            with _report_invariant_failure(step):
                events.extend(self._energy.tick_wake(cell, cfg, step))
            cell.u_prev_ratio = cell.u_ratio.copy()
            newly_sleeping = None
            n_clipped = 0

        self._step = stop
        self._control_index += 1
        self._last_kpi = kpi.result()
        truncated = stop == self._episode_steps
        if truncated:
            events.append({
                "step": stop, "t_s": stop * cfg.physics_step_s, "ev": "episode_end",
                **asdict(self.get_kpi_raw_episode()),
            })
        return StepResult(
            self._observe(cfg), self._last_kpi, False, truncated, events,
            {"clipped": clipped, "step_index": self._control_index},
        )

    def _physics(
        self, cfg: ScenarioConfig, step: int, newly_sleeping: NDArray[np.bool_] | None
    ) -> tuple[list[dict], float, int]:
        cell, ue = self._cell, self._ue
        ue.pos_m, ue.heading_rad = self._mobility.move_ues(cfg, ue.pos_m, ue.heading_rad)
        ue.rsrp_dbm, sinr = self._radio(cfg, self._channel, cell, ue.pos_m)
        connection = self._connectivity.connection_step(
            ue.rsrp_dbm, sinr, ue.serving, ue.ttt_cnt, ue.n310_cnt, ue.n311_cnt,
            ue.t310_step, ue.backlog_bit, cell.mode, newly_sleeping, cfg,
            sinr_hist_db=ue.sinr_hist_db, hist_len=ue.hist_len, step=step,
        )
        ue.serving = connection.serving
        ue.ttt_cnt = connection.ttt_cnt
        ue.n310_cnt, ue.n311_cnt, ue.t310_step = (
            connection.n310_cnt, connection.n311_cnt, connection.t310_step
        )
        ue.sinr_hist_db, ue.hist_len = connection.sinr_hist_db, connection.hist_len
        connected = ue.serving >= 0
        serving = ue.serving[connected]
        if np.any(ue.serving < -1) or np.any(serving >= len(cell.mode)):
            raise CoreInvariantError("serving references an invalid cell")
        if np.any(cell.mode[serving] != Mode.on):
            raise CoreInvariantError("serving cell must be on after connectivity")
        ue.sinr_db.fill(np.nan)
        ue.sinr_db[connected] = sinr[connected, serving]
        ue.demand_bps = np.where(connected, self._demand_bps, 0.0)
        eta = spectral_eff(
            np.where(connected, ue.sinr_db, -np.inf),
            cfg.se_alpha, cfg.se_snr_min_db, cfg.se_max_bps_hz,
        )
        allocation = self._scheduler.schedule(
            ue.serving, cell.mode, ue.demand_bps, eta, connection.backlog_bit, cfg.n_rb,
            cfg.scs_khz, cfg.physics_step_s, cfg.latency_base_ms, cfg.latency_cap_ms,
        )
        ue.served_bps = allocation.served_bps
        ue.backlog_bit = allocation.backlog_bit
        ue.prb_alloc = allocation.prb_alloc
        ue.latency_ms = allocation.latency_ms
        cell.u_ratio = allocation.u_ratio
        cell.n_ue = np.bincount(serving, minlength=len(cell.mode)).astype(np.int32)
        cell.cpu_pct = self._energy.cpu(cell.u_ratio, cell.n_ue, cell.mode, cfg)
        cell.p_w = self._energy.power(cell.mode, cell.tx_dbm, cfg)
        on = cell.mode == Mode.on
        finite = (
            ue.pos_m, ue.heading_rad, ue.demand_bps, ue.served_bps, ue.backlog_bit,
            ue.prb_alloc, ue.latency_ms[connected], cell.u_ratio, cell.cpu_pct[on], cell.p_w,
        )
        if any(not np.isfinite(array).all() for array in finite):
            raise CoreInvariantError("non-finite physics state")
        prb = np.bincount(serving, weights=ue.prb_alloc[connected], minlength=len(cell.mode))
        if np.any(prb > cfg.n_rb + 1e-9):
            raise CoreInvariantError("PRB allocation exceeds n_rb")
        energy_kwh = float(np.sum(cell.p_w) * cfg.physics_step_s / 3_600_000)
        self._energy_kwh += energy_kwh
        return connection.events, energy_kwh, len(serving)

    @staticmethod
    def _radio(cfg: ScenarioConfig, channel: ChannelModel, cell: CellState, pos: F64Array
               ) -> tuple[F64Array, F64Array]:
        loss, _ = channel.loss_db(cell.pos_m, pos)
        if not np.isfinite(loss).all():
            raise CoreInvariantError("channel loss must be finite")
        rsrp = rsrp_from_loss(cell.tx_dbm, cell.mode, cfg.n_rb, loss)
        sinr = sinr_matrix(rsrp, cell.u_prev_ratio, cfg.scs_khz, cfg.nf_db)
        if not np.isfinite(sinr[:, cell.mode == Mode.on]).all():
            raise CoreInvariantError("on-cell SINR must be finite")
        return rsrp, sinr

    def _require_reset(self) -> ScenarioConfig:
        if self._cfg is None:
            raise RuntimeError("call reset before using the core")
        return self._cfg

    def _validate_control(self, control: CoreControl) -> CoreControl:
        if not isinstance(control, CoreControl):
            raise TypeError("control must be a CoreControl")
        if not isinstance(control.sleep, np.ndarray) or control.sleep.dtype != np.bool_:
            raise TypeError("sleep must be a bool ndarray")
        if not isinstance(control.tx_dbm, np.ndarray) or control.tx_dbm.dtype not in (
            np.dtype(np.float32), np.dtype(np.float64)
        ):
            raise TypeError("tx_dbm must be a float32 or float64 ndarray")
        shape = self._cell.mode.shape
        if control.sleep.shape != shape or control.tx_dbm.shape != shape:
            raise ValueError("sleep and tx_dbm must have one entry per cell")
        if not np.isfinite(control.tx_dbm).all():
            raise ValueError("tx_dbm must be finite")
        return CoreControl(control.sleep, control.tx_dbm.astype(np.float64, copy=False))

    def _observe(self, cfg: ScenarioConfig) -> Observation:
        cell, ue = self._cell, self._ue
        latency = ue.latency_ms[np.isfinite(ue.latency_ms)]
        return Observation(
            self._sampled_mode.copy(), cell.tx_dbm.copy(), cell.n_ue.copy(),
            cell.u_ratio.copy(), cell.cpu_pct.copy(), cell.p_w.copy(),
            self._step * cfg.physics_step_s, self._energy_kwh, float(np.sum(cell.p_w)),
            int(np.count_nonzero(ue.serving >= 0)),
            float(np.mean(latency)) if latency.size else float("nan"),
        )

    def get_kpi_raw(self) -> KpiRaw:
        self._require_reset()
        return self._last_kpi

    def get_kpi_raw_episode(self) -> KpiRawEpisode:
        self._require_reset()
        return cast(KpiRawEpisode, self._episode_kpi.result(episode=True))

    def get_episode_latency_samples(self) -> F64Array:
        self._require_reset()
        return self._episode_kpi.latency_samples_ms()

    def get_render_state(self) -> dict:
        cfg = self._require_reset()
        return {
            **asdict(self._observe(cfg)),
            "cell_pos_m": self._cell.pos_m.copy(),
            "ue_pos_m": self._ue.pos_m.copy(),
            "serving": self._ue.serving.copy(),
            "rlf": self._ue.t310_step >= 0,
            "drop": self._last_drop.copy(),
        }
