import hashlib
import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import get_type_hints


@dataclass(frozen=True)
class ScenarioConfig:
    """Indoor schema 0.4.0. Type annotations also define allowed null positions."""

    name: str
    description: str
    scenario: str
    role: str
    schema_version: str
    base_ref: str | None
    shifted_params: tuple[str, ...]
    declared_on: str
    bandwidth_mhz: int
    scs_khz: int
    n_rb: int
    o2i_enabled: bool
    o2i_model: str | None
    layer_name: tuple[str, ...]
    layer_layout: tuple[str, ...]
    layer_carrier_ghz: tuple[float, ...]
    layer_channel_pathloss: tuple[str, ...]
    layer_channel_los_probability: tuple[str, ...]
    layer_sf_corr_dist_m: tuple[tuple[float, float, float | None], ...]
    layer_h_bs_m: tuple[float, ...]
    layer_min_bs_ut_distance_2d_m: tuple[float, ...]
    layer_cell_selection_bias_db: tuple[float, ...]
    room_size_m: tuple[float, ...]
    layout_rows: int
    layout_sites_per_row: int
    layout_x0_m: float
    layout_x_step_m: float
    layout_row_y_m: tuple[float, ...]
    n_sites: int | None
    isd_m: float
    cells_per_site: int
    micro_per_macro_trxp: int | None
    cluster_radius_m: float | None
    micro_micro_min_m: float | None
    macro_micro_min_m: float | None
    cell_radius_m: float | None
    n_ue_per_trxp: int
    ue_distribution: str
    ue_cluster_share_ratio: float | None
    ue_group_share_ratio: tuple[float, ...]
    ue_group_env: tuple[str, ...]
    ue_group_speed_kmh: tuple[float, ...]
    ue_group_h_ut_m: tuple[float, ...]
    ue_group_floor_height_m: tuple[float | None, ...]
    ue_group_n_floors_max_range: tuple[tuple[int, int] | None, ...]
    ue_mobility_model: str
    design_peak_prb_ratio: float
    design_ue_per_trxp: int
    traffic_scale: float
    load_profile_ratios: tuple[float, ...]
    load_profile_selection: str
    scheduler_policy: str
    se_model: str
    se_alpha: float
    se_snr_min_db: float
    se_max_bps_hz: float
    layer_tx_max_dbm: tuple[float, ...]
    layer_tx_dynamic_range_db: tuple[float, ...]
    layer_power_model_class: tuple[str, ...]
    layer_n_trx: tuple[int, ...]
    layer_p0_w_per_trx: tuple[float, ...]
    layer_p_sleep_w_per_trx: tuple[float, ...]
    layer_power_slope: tuple[float, ...]
    t_wake_s: float
    nf_db: float
    sinr_min_db: float
    rlf_timer_s: float
    rlf_n310: int
    rlf_n311: int
    rlf_in_sync_offset_db: float
    drop_threshold_pct: float
    latency_threshold_ms: float
    latency_base_ms: float
    latency_cap_ms: float
    cpu_threshold_pct: float
    cpu_idle_pct: float
    cpu_design_pct: float
    cpu_prb_weight: float
    prb_threshold_pct: float
    ho_a3_offset_db: float
    ho_hysteresis_db: float
    ho_ttt_ms: int
    control_step_s: float
    physics_step_s: float
    episode_length_s: float
    init_connection: str
    init_cell_state: str
    warmup_s: float

    @property
    def cfg_hash(self) -> str:
        return cfg_hash(self)


FIELD_TYPES = get_type_hints(ScenarioConfig)
IDENTITY_KEYS = frozenset({"name", "description", "role", "base_ref", "shifted_params"})


def cfg_hash(cfg: ScenarioConfig | Mapping[str, object]) -> str:
    data = asdict(cfg) if isinstance(cfg, ScenarioConfig) else dict(cfg)
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:16]
