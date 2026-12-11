"""CINEMA-01/03: SDR delivery transforms, kept apart from the artistic look (docs/CINEMA-01-03.md).

The look ends in display-linear light: 0-1, relative to display white, as the viewer should see it. A delivery transform only
chooses the code that makes one assumed display reproduce that light: code = EOTF^-1(light). It never changes the picture's
intent. In particular the BT.709 camera curve (an OETF for scene light) is not applied: with a BT.1886 display it would add an
end-to-end exponent of about 1.25 (18% to white; more in the shadows) on top of the look's own contrast.

All of them: BT.709 primaries and matrix, limited range (black 16, white 235; 64 and 940 in 10 bits), 4:2:0 with left-sited
chroma, deterministic dither before quantisation.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Delivery:
    transfer: str            # cinema.Look.transfer: the code
    tag: str                 # FFmpeg's name of the transfer characteristics written in the file
    display: str             # the display that reproduces the display-linear light exactly
    note: str


DELIVERY = {
    "srgb": Delivery("srgb", "iec61966-2-1", "sRGB (piecewise), a desktop monitor", "the honest label of an sRGB code; YouTube converts this tag to BT.709"),
    "srgb-bt709": Delivery("srgb", "bt709", "sRGB (piecewise), through a player that shows BT.709 video as if it were sRGB", "compatibility: the same signal as srgb with the tag players expect (CINEMA-01/01 and 02)"),
    "bt1886": Delivery("power 2.4", "bt709", "BT.1886 with ideal black (a pure 2.4 power)", "conventional SDR mastering: the BT.709 tag with its reference display"),
    "power22": Delivery("power 2.2", "bt709", "a pure 2.2 power", "between the two; the smallest worst case among the three displays"),
}
REFERENCE_WHITE, REFERENCE_BLACK = 100.0, 0.0      # cd/m^2 assumed for BT.1886 here


def bt1886(code, white=REFERENCE_WHITE, black=REFERENCE_BLACK, gamma=2.4):
    """Rec. ITU-R BT.1886 Annex 1: screen luminance (cd/m^2) of a normalised signal."""
    w, k = white ** (1 / gamma), black ** (1 / gamma)
    return (w - k) ** gamma * np.maximum(np.asarray(code, float) + k / (w - k), 0.0) ** gamma


def bt1886_inverse(luminance, white=REFERENCE_WHITE, black=REFERENCE_BLACK, gamma=2.4):
    """The signal that shows a luminance; levels below the display's black become 0."""
    w, k = white ** (1 / gamma), black ** (1 / gamma)
    return np.clip((np.maximum(np.asarray(luminance, float), 0.0) ** (1 / gamma) - k) / (w - k), 0.0, 1.0)


def encode(light, transfer):
    """The code of a display-linear value, as cinema_present.frag computes it."""
    x = np.asarray(light, float)
    if transfer == "srgb":
        return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-12) ** (1 / 2.4) - 0.055)
    return np.maximum(x, 0.0) ** (1.0 / float(transfer.split()[1]))


def decode(code, display):
    """Relative light of a code on a display: "srgb", "power g", or "inverse camera" (a player that undoes the BT.709 OETF)."""
    c = np.maximum(np.asarray(code, float), 0.0)
    if display == "srgb":
        return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    if display == "inverse camera":
        return np.where(c < 0.081, c / 4.5, ((c + 0.099) / 1.099) ** (1 / 0.45))
    return c ** float(display.split()[1])


def camera(light):
    """The BT.709 OETF, for diagnostics only."""
    x = np.asarray(light, float)
    return np.where(x < 0.018, 4.5 * x, 1.099 * np.maximum(x, 1e-12) ** 0.45 - 0.099)
