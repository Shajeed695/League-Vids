"""Standard detector settings, separate from editorial preferences.

Frame counts refer to the standard half-second samples unless noted.
Pixel measurements within a crop use that crop's own coordinate system.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DigitSettings:
    brightness: int = 145
    level_error: int = 4
    digit_error: int = 15
    runner_up_margin: int = 1
    max_glyph_width: int = 11
    split_widths: tuple = (9, 10)
    max_gold_digits: int = 5
    max_other_digits: int = 3
    missing_height: int = 1
    glyph_size: tuple = (8, 12)
    normalized_brightness: int = 127


@dataclass(frozen=True)
class SpellSettings:
    ready_colour: int = 15
    ready_brightness: int = 42
    min_countdown: int = 2
    preceding_samples: int = 2
    ready_lookback: int = 5
    following_samples: int = 3
    consistent_samples: int = 2
    cooldown_min_samples: int = 4
    cooldown_offset_samples: int = 5
    recast_lookback: int = 6
    recast_tolerance_seconds: float = 0.5


@dataclass(frozen=True)
class BattlefieldSettings:
    red_min: tuple = (0, 0, 120)
    red_max: tuple = (142, 148, 255)
    red_green_difference: int = 62
    close_kernel: tuple = (1, 4)
    open_kernel: tuple = (2, 16)
    bar_width: tuple = (16, 55)
    bar_height: tuple = (2, 6)
    bar_min_x: int = 13
    bar_min_y: int = 5
    bar_max_y: int = 428
    badge_brightness: int = 73
    badge_red_difference: int = 15
    badge_peak_red: int = 120
    upper_rail_brightness: int = 83
    lower_rail_brightness: int = 88
    feed_top_edge: int = 45
    feed_bottom_edge: int = 72
    feed_left_edge: int = 47
    feed_right_edge: int = 82
    feed_bg_difference: int = 28
    feed_texture: int = 20
    feed_size: tuple = (6, 6)
    feed_change: int = 25
    feed_spacing_samples: int = 3


@dataclass(frozen=True)
class GameplaySettings:
    max_level_change: int = 1
    max_cs_change: int = 12
    trade_nearby_seconds: int = 2
    trade_enemy_samples: int = 2
    trade_spacing_seconds: int = 5
    balance_tolerance: int = 5
    spend_tolerance: int = 10
    spend_tolerance_per_second: int = 3


@dataclass(frozen=True)
class InventorySettings:
    fingerprint_size: tuple = (28, 28)
    fingerprint_inset: int = 2
    feature_size: tuple = (10, 10)
    texture: int = 16
    similarity: float = 0.64
    trinket_similarity: float = 0.60
    trinket_margin: float = 0.15
    trinket_votes: int = 3
    stable_samples: int = 5
    history_samples: int = 50
    history_block: int = 4


@dataclass(frozen=True)
class ClockSettings:
    first_seconds: int = 210
    step_seconds: int = 120
    resize_factor: int = 4
    allowlist: str = "0123456789:"


@dataclass(frozen=True)
class HudSettings:
    kda_brightness: int = 142
    glyph_height: tuple = (10, 15)
    slash_width: tuple = (4, 8)
    slash_area_limit: int = 24
    field_size: tuple = (16, 20)
    kda_lead_seconds: int = 3
    kda_difference: int = 22
    stable_seconds: int = 1
    opening_dense_seconds: int = 10
    opening_retry_seconds: int = 5
    min_gameplay_fraction: float = 0.35
    min_region_anchors: int = 2
    health_green: int = 48
    health_green_red: int = 19
    health_green_blue: int = 15
    health_rows: int = 3
    regen_green: int = 70
    health_start_px: int = 10
    health_gap_px: int = 20
    health_text_brightness: int = 160
    recall_green: int = 65
    recall_green_red: int = 40
    recall_blue_red: int = 28
    recall_blue_margin: int = 24
    recall_rows: int = 5
    recall_border: int = 72
    recall_start_px: int = 8
    banner_red: int = 167
    banner_green: int = 145
    banner_red_blue: int = 38
    banner_red_green: int = 60
    banner_pixels: int = 550
    banner_spacing_seconds: int = 4
    ocr_scale: int = 2


@dataclass(frozen=True)
class OverviewSettings:
    scene_threshold: int = 24
    min_scene_samples: int = 4


@dataclass(frozen=True)
class EventSettings:
    """Temporal confirmation only. Health and channel fill are fractions."""

    clock_votes: int = 2
    clock_tolerance_seconds: int = 3
    recall_start: float = 0.7
    recall_seconds: tuple = (8, 4)
    recall_tolerance: float = 0.09
    recall_samples: int = 5
    recall_tail: float = 0.26
    regen_samples: int = 9
    regen_min: float = 0.72
    regen_tolerance: float = 0.03
    recall_spacing_seconds: int = 5
    recall_score_seconds: int = 2
    max_score_jump: int = 5
    empty_samples: int = 6
    death_match_seconds: int = 5
    respawn_delay_seconds: int = 8
    damage_samples: int = 4
    damage_spacing_seconds: int = 5
    damage_fraction: float = 0.11
    objective_spacing_seconds: int = 8
    delayed_death_seconds: int = 12


OVERVIEW = OverviewSettings()
HUD = HudSettings()
EVENT = EventSettings()
DIGIT = DigitSettings()
SPELL = SpellSettings()
BATTLEFIELD = BattlefieldSettings()
GAMEPLAY = GameplaySettings()
INVENTORY = InventorySettings()
CLOCK = ClockSettings()
