"""
src/core/thresholds.py — the tuning surface.

Every number that decides whether a frame is sharp enough, bright enough, clean enough, well composed enough
— and how many stars that is worth — lives here. Retuning the studio for a different body means editing this
file and nothing else.

Values are the ones calibrated against the author's DSLR shooting portraits and floral work
(see docs/ARCHITECTURE.md → known debt). They are *not* universal: a higher-resolution sensor shifts the
sharpness bands, a different noise profile shifts the grain bands.

Naming states the operator the call site uses, so a boundary is never guessed:
- `_ABOVE` — the rule trips when the value is exceeded (`x > CONST`)
- `_BELOW` — the rule trips when the value is undercut (`x < CONST`)
- `_MIN` / `_MAX` — inclusive bounds of a band (`CONST <= x <= CONST`)

`tests/test_thresholds.py` pins these numbers. Changing one is a deliberate, reviewable act, not a typo.
"""

# ---------------------------------------------------------------- focus / camera shake
SHARPNESS_BLURRY_BELOW = 50.0        # effective sharpness under this is BLURRY
SHARPNESS_MODERATE_BELOW = 150.0     # under this (but above BLURRY) is MODERATE, otherwise SHARP
FOCAL_SHARPNESS_BOKEH_GATE = 50.0    # subject must be crisper than this before soft borders count as bokeh

# ---------------------------------------------------------------- exposure
UNDEREXPOSED_BELOW = 60.0            # mean luma under this is UNDEREXPOSED
OVEREXPOSED_ABOVE = 200.0            # mean luma over this is OVEREXPOSED

# ---------------------------------------------------------------- highlight / shadow clipping
PIXEL_SATURATED_MIN = 250            # a pixel at or above this luma is clipped high
PIXEL_CRUSHED_MAX = 5                # a pixel at or below this luma is clipped low
HIGHLIGHT_CLIPPED_PCT_ABOVE = 1.5    # share of the frame allowed to burn out
SHADOW_CLIPPED_PCT_ABOVE = 2.0       # share of the frame allowed to crush to black

# ---------------------------------------------------------------- ISO grain
NOISE_MODERATE_ABOVE = 4.5           # residual over this is MODERATE_NOISE
NOISE_HIGH_ABOVE = 7.5               # residual over this is HIGH_NOISE

# ---------------------------------------------------------------- depth of field
BOKEH_BORDER_RATIO_BELOW = 0.45      # borders this much softer than the subject read as creamy bokeh
DEEP_DOF_BORDER_RATIO_ABOVE = 0.75   # borders this close to the subject mean the frame is fully in focus

# ---------------------------------------------------------------- composition
COMPOSITION_THIRDS_PCT_ABOVE = 40.0      # edge mass on the 1/3 lines that earns RULE_OF_THIRDS
COMPOSITION_CENTERED_PCT_ABOVE = 35.0    # edge mass dead centre that earns CENTERED
COMPOSITION_SYMMETRY_ERROR_BELOW = 18.0  # left/right mismatch tolerated for SYMMETRIC
COMPOSITION_SYMMETRIC_CENTER_PCT_BELOW = 45.0
COMPOSITION_SCORE_DEFAULT = 75
COMPOSITION_SCORE_SYMMETRIC = 90
COMPOSITION_SCORE_THIRDS = 95
COMPOSITION_SCORE_CENTERED = 88

# ---------------------------------------------------------------- TQI (0-100)
TQI_BASE = 70.0
TQI_SHARPNESS_STRONG_ABOVE = 120.0
TQI_SHARPNESS_OK_ABOVE = 60.0
TQI_SHARPNESS_POOR_BELOW = 40.0
TQI_SHARPNESS_STRONG_BONUS = 15.0
TQI_SHARPNESS_OK_BONUS = 8.0
TQI_SHARPNESS_PENALTY = 25.0
TQI_EXPOSURE_OK_BONUS = 10.0
TQI_EXPOSURE_PENALTY = 15.0
TQI_CLIPPING_OK_BONUS = 5.0
TQI_CLIPPING_PENALTY = 10.0
TQI_NOISE_CLEAN_BONUS = 5.0
TQI_NOISE_HIGH_PENALTY = 10.0
TQI_BOKEH_BONUS = 5.0
TQI_EYES_OPEN_BONUS = 5.0
TQI_BLINK_PENALTY = 15.0
TQI_COLOR_HARMONY_MIN = 90           # inclusive: harmony score at or above this counts as deliberate
TQI_COLOR_HARMONY_BONUS = 5.0
TQI_AESTHETIC_STRONG_MIN = 8.5       # inclusive aesthetic score that lifts TQI
TQI_AESTHETIC_STRONG_BONUS = 10.0
TQI_AESTHETIC_WEAK_BELOW = 6.0
TQI_AESTHETIC_WEAK_PENALTY = 15.0
TQI_MIN = 0
TQI_MAX = 100

# ---------------------------------------------------------------- stars (1-5)
STARS_FIVE_TQI_MIN = 80              # inclusive TQI for five stars
STARS_FOUR_TQI_MIN = 65
STARS_THREE_TQI_MIN = 50

# ---------------------------------------------------------------- overall score
SHARPNESS_NORMALIZE_CAP = 200.0
OVERALL_WEIGHT_SHARPNESS = 0.6
OVERALL_WEIGHT_COMPOSITION = 0.4

# ---------------------------------------------------------------- duplicates
DUPLICATE_DISTANCE_MAX = 6           # 64-bit dHash Hamming distance that folds a burst into one keeper

# ---------------------------------------------------------------- read-failure fallback
FALLBACK_TQI_ON_ERROR = 50           # tracked as debt: a crash still produces a plausible score
FALLBACK_STARS_ON_ERROR = 3

# ---------------------------------------------------------------- Stage 2 promotion
STAGE2_TQI_MIN = 65                  # inclusive
STAGE2_STARS_MIN = 4
STAGE2_AESTHETIC_MIN = 8.0
STAGE2_EFFECTIVE_SHARPNESS_MIN = 50.0
STAGE2_LOW_TQI_BELOW = 60            # under this the notes file records a rejection reason

# ---------------------------------------------------------------- export defaults
EXPORT_MIN_STARS = 4
EXPORT_MIN_TQI = 65

# ---------------------------------------------------------------- NIMA-style aesthetic engine
AESTHETIC_COLOR_BASE = 7.0
AESTHETIC_SATURATION_OK_MIN = 50.0
AESTHETIC_SATURATION_OK_MAX = 140.0
AESTHETIC_SATURATION_OK_BONUS = 1.8
AESTHETIC_SATURATION_HIGH_ABOVE = 140.0
AESTHETIC_SATURATION_HIGH_BONUS = 0.8
AESTHETIC_SATURATION_PENALTY = 1.0
AESTHETIC_HUE_SPREAD_OK_MIN = 25.0
AESTHETIC_HUE_SPREAD_OK_MAX = 60.0
AESTHETIC_HUE_SPREAD_BONUS = 1.0

AESTHETIC_COMPOSITION_BASE = 7.0
AESTHETIC_THIRDS_PCT_ABOVE = 38.0
AESTHETIC_CENTER_PCT_STRONG_ABOVE = 35.0
AESTHETIC_CENTER_PCT_OK_ABOVE = 25.0
AESTHETIC_COMPOSITION_STRONG_BONUS = 2.2
AESTHETIC_COMPOSITION_OK_BONUS = 1.2
AESTHETIC_COMPOSITION_PENALTY = 0.5

AESTHETIC_PURITY_BASE = 8.0
AESTHETIC_NOISE_CLEAN_BELOW = 3.5
AESTHETIC_NOISE_CLEAN_BONUS = 1.8
AESTHETIC_NOISE_HEAVY_ABOVE = 7.0
AESTHETIC_NOISE_HEAVY_PENALTY = 2.5
AESTHETIC_NOISE_MODERATE_BONUS = 0.5

AESTHETIC_EXPOSURE_BASE = 8.0
AESTHETIC_LUMA_OK_MIN = 80.0
AESTHETIC_LUMA_OK_MAX = 160.0
AESTHETIC_LUMA_OK_BONUS = 1.5
AESTHETIC_LUMA_EXTREME_BELOW = 40.0
AESTHETIC_LUMA_EXTREME_ABOVE = 210.0
AESTHETIC_LUMA_EXTREME_PENALTY = 2.0

AESTHETIC_WEIGHT_COLOR = 0.30
AESTHETIC_WEIGHT_COMPOSITION = 0.30
AESTHETIC_WEIGHT_PURITY = 0.25
AESTHETIC_WEIGHT_EXPOSURE = 0.15
AESTHETIC_SCORE_MIN = 1.0
AESTHETIC_SCORE_MAX = 10.0
AESTHETIC_LABEL_MASTERPIECE_MIN = 9.0   # inclusive final score for the Masterpiece label
AESTHETIC_LABEL_HIGH_MIN = 7.8
AESTHETIC_LABEL_GOOD_MIN = 6.5

# ---------------------------------------------------------------- emotion / smile
EYE_SHARPNESS_SMILE_ABOVE = 40.0     # an open eye crisper than this reads as engaged, not mid-blink
SMILE_SCORE_NEUTRAL = 75
SMILE_SCORE_BRIGHT = 92
SMILE_SCORE_WEAK = 40
