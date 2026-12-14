"""
src/core/image_stats.py - Whole-frame reductions that stream the pixels once.

NumPy's std/var/percentile on a 24 MP uint8 frame first materialises a float64 copy
(~190 MB) of the whole image, so the reduction is bound by memory traffic rather than
by arithmetic. The OpenCV equivalents accumulate in double over the original bytes,
and a percentile of integer pixel values can be read off a 256-bin histogram. Values
are unchanged except for last-bit accumulation order; tests/test_image_stats.py checks
both against NumPy.
"""

import cv2
import numpy as np


def means(image):
    """Per-channel mean as a 4-tuple (the fourth is 0 for 3-channel input)."""
    return cv2.mean(image)


def stddev(image):
    """Population standard deviation of every value in `image`."""
    return float(cv2.meanStdDev(image)[1].item())


def percentiles(gray, positions):
    """
    Linear-interpolated percentiles of a uint8 frame, in the order requested.

    Equivalent to ``numpy.percentile(gray, q)`` with the default ``method="linear"``:
    the virtual index ``q / 100 * (n - 1)`` is resolved against the cumulative
    histogram instead of a sorted copy of the frame.
    """
    counts = np.bincount(np.ravel(gray), minlength=256)
    cumulative = np.cumsum(counts)
    total = int(cumulative[-1])
    values = []
    for position in positions:
        virtual = position / 100.0 * (total - 1)
        lower_index = int(np.floor(virtual))
        fraction = virtual - lower_index
        # The pixel at sorted index i is the smallest level whose cumulative count exceeds i.
        lower = int(np.searchsorted(cumulative, lower_index, side="right"))
        upper = int(np.searchsorted(cumulative, lower_index + 1, side="right"))
        values.append(lower + (upper - lower) * fraction)
    return values
