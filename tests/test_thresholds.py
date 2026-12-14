"""Pinning the tuning surface.

These are the numbers docs/WORKFLOW.md publishes and the photographer's eye is calibrated against. A change
here is a decision about what counts as a good frame, so it must be visible in a diff and intentional.
"""

from src.core import thresholds


def test_stage_one_reject_bands():
    assert thresholds.SHARPNESS_BLURRY_BELOW == 50.0
    assert thresholds.UNDEREXPOSED_BELOW == 60.0
    assert thresholds.OVEREXPOSED_ABOVE == 200.0
    assert thresholds.HIGHLIGHT_CLIPPED_PCT_ABOVE == 1.5
    assert thresholds.SHADOW_CLIPPED_PCT_ABOVE == 2.0
    assert thresholds.NOISE_HIGH_ABOVE == 7.5


def test_duplicate_clustering_distance():
    assert thresholds.DUPLICATE_DISTANCE_MAX == 6


def test_tqi_composes_from_base_plus_adjustments():
    assert thresholds.TQI_BASE == 70.0
    assert thresholds.TQI_MIN == 0
    assert thresholds.TQI_MAX == 100
    penalties = [
        thresholds.TQI_SHARPNESS_PENALTY,
        thresholds.TQI_EXPOSURE_PENALTY,
        thresholds.TQI_CLIPPING_PENALTY,
        thresholds.TQI_NOISE_HIGH_PENALTY,
        thresholds.TQI_BLINK_PENALTY,
        thresholds.TQI_AESTHETIC_WEAK_PENALTY,
    ]
    assert all(value > 0 for value in penalties)
    assert sum(penalties) > thresholds.TQI_BASE  # a frame failing everything cannot stay above the floor


def test_star_ladder_is_ordered():
    assert thresholds.STARS_FIVE_TQI_MIN > thresholds.STARS_FOUR_TQI_MIN > thresholds.STARS_THREE_TQI_MIN


def test_stage_two_promotion_gate():
    assert thresholds.STAGE2_TQI_MIN == 65
    assert thresholds.STAGE2_STARS_MIN == 4
    assert thresholds.STAGE2_AESTHETIC_MIN == 8.0
    assert thresholds.STAGE2_EFFECTIVE_SHARPNESS_MIN == 50.0
    assert thresholds.STAGE2_LOW_TQI_BELOW < thresholds.STAGE2_TQI_MIN


def test_aesthetic_weights_sum_to_one():
    total = (thresholds.AESTHETIC_WEIGHT_COLOR + thresholds.AESTHETIC_WEIGHT_COMPOSITION
             + thresholds.AESTHETIC_WEIGHT_PURITY + thresholds.AESTHETIC_WEIGHT_EXPOSURE)
    assert round(total, 6) == 1.0


def test_export_defaults_match_the_stage_two_gate():
    assert thresholds.EXPORT_MIN_STARS == thresholds.STAGE2_STARS_MIN
    assert thresholds.EXPORT_MIN_TQI == thresholds.STAGE2_TQI_MIN


def test_bands_do_not_overlap():
    assert thresholds.NOISE_MODERATE_ABOVE < thresholds.NOISE_HIGH_ABOVE
    assert thresholds.SHARPNESS_BLURRY_BELOW < thresholds.SHARPNESS_MODERATE_BELOW
    assert thresholds.BOKEH_BORDER_RATIO_BELOW < thresholds.DEEP_DOF_BORDER_RATIO_ABOVE
    assert thresholds.AESTHETIC_LUMA_OK_MIN < thresholds.AESTHETIC_LUMA_OK_MAX
