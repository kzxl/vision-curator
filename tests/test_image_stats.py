"""Equivalence tests for the streaming reductions in src/core/image_stats.py."""

import numpy as np
import pytest

from src.core import image_stats


def _frames():
    rng = np.random.default_rng(20261214)
    return {
        "noise": rng.integers(0, 256, size=(40, 60), dtype=np.uint8),
        "constant": np.full((12, 9), 77, dtype=np.uint8),
        "bimodal": np.where(rng.random((25, 25)) > 0.5, 5, 250).astype(np.uint8),
        "ramp": np.tile(np.arange(256, dtype=np.uint8), (4, 1)),
        "clipped": np.clip(rng.normal(128, 90, (30, 40)), 0, 255).astype(np.uint8),
    }


@pytest.mark.parametrize("name", list(_frames()))
def test_stddev_matches_numpy(name):
    frame = _frames()[name]
    assert image_stats.stddev(frame) == pytest.approx(float(np.std(frame)), rel=1e-12, abs=1e-12)


def test_means_match_numpy_per_channel():
    rgb = np.dstack([
        np.full((6, 8), 10, dtype=np.uint8),
        np.full((6, 8), 200, dtype=np.uint8),
        np.arange(48, dtype=np.uint8).reshape(6, 8),
    ])
    b, g, r, _ = image_stats.means(rgb)
    assert (round(r, 6), round(g, 6), round(b, 6)) == (round(float(np.mean(rgb[..., 2])), 6),
                                                      200.0, 10.0)


@pytest.mark.parametrize("name", list(_frames()))
@pytest.mark.parametrize("position", [0, 1, 5, 25, 50, 61, 95, 99, 100])
def test_percentiles_match_numpy(name, position):
    frame = _frames()[name]
    got = image_stats.percentiles(frame, [position])[0]
    want = float(np.percentile(frame, position))
    assert got == pytest.approx(want, rel=1e-12, abs=1e-12)


def test_percentiles_match_numpy_when_asked_for_several_at_once():
    frame = _frames()["clipped"]
    assert image_stats.percentiles(frame, (5, 95)) == pytest.approx(list(np.percentile(frame, (5, 95))))


def test_a_narrow_band_frame_keeps_its_dynamic_range():
    frame = np.full((50, 50), 128, dtype=np.uint8)
    low, high = image_stats.percentiles(frame, (5, 95))
    assert (low, high) == (128.0, 128.0)
    assert image_stats.stddev(frame) == 0.0


def test_percentiles_read_a_strided_channel_view():
    rgb = np.dstack([np.arange(64, dtype=np.uint8).reshape(8, 8),
                     np.zeros((8, 8), dtype=np.uint8),
                     np.zeros((8, 8), dtype=np.uint8)])
    blue = rgb[:, :, 0]
    assert image_stats.percentiles(blue, (5, 95)) == pytest.approx(list(np.percentile(blue, (5, 95))))
