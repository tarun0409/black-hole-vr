# Playback test guide

How to find out what a headset, a player or YouTube does to our picture. Files: `renders/refinements/CINEMA-01/03/playback/` (made by `tools/cinema03_playback.py`). **Nothing has been tested on a device or uploaded.**

## Files

| File | Use |
| --- | --- |
| `calibration-7680x3840-10bit-mono-360.mp4` | the main test, if the headset plays 8K 10-bit |
| `calibration-7200x3600-8bit-mono-360.mp4` | the fallback, at Meta's recommended maximum size |
| `calibration-7680x3840-10bit-srgb-tag-mono-360.mp4` | identical samples with an sRGB label: does the player read labels? |
| `calibration-compact-3840x1920-8bit-mono-360.mp4` | small copy for a quick look; do not judge the lines with it |
| `lines-7680x3840-10bit-mono-360.mp4` | the line test, in two thicknesses: use this one for the display's curve |
| `youtube-test-7680x3840-10bit-mono-360.mp4` | for an eventual **unlisted** upload, by the owner |

## Calibration video (69 s, held pictures)

| Seconds | Picture | Version |
| --- | --- | --- |
| 0–12 | Near-black squares (row 1), dark lines (row 2) | the same for all |
| 12–18 | Bright lines (row 3) | the same for all |
| 18–23, 23–28, 28–33 | Colour chart | P, Q, R |
| 33–37, 37–41, 41–45 | Film start | P, Q, R |
| 45–49, 49–53, 53–57 | Photon sphere, rear view turned to the front | P, Q, R |
| 57–61, 61–65, 65–69 | Close disk | P, Q, R |

P = sRGB code (current), Q = 1/2.2 code, R = 1/2.4 code (BT.1886). All three aim at the same light. Each would look exactly right on its own display.

**Before starting:** dark room, headset brightness at a level you would use for a film (write it down), two minutes for your eyes to adapt.

**Write down:**
1. **Row 1:** the darkest square you can tell from the background. Meta's guide expects nothing below 13.
2. **P, Q, R:** which do you *like* best for the film start, the rear view and the disk? Is any washed out or too dark?
3. With the sRGB-label copy: does anything look different?

Rows 2 and 3 also appear here, but read them from the next file.

## Line test (32 s)

Dark lines of 4 pixels (0–8 s) and 8 pixels (8–16 s), then bright lines of 4 (16–24 s) and 8 pixels (24–32 s). Squint or defocus until the lines blur, and write down which square melts into them, four numbers in all.

The squares compare light with light, so the answer does not depend on taste. It does depend on the display's curve and on how the player resizes the picture. Many players probably blend neighbouring pixels in code values, which darkens thin lines:

| Display decodes as | Dark, 4 px | Dark, **8 px** | Bright, 4 px | Bright, **8 px** |
| --- | --- | --- | --- | --- |
| sRGB | 31–32 | **32** | 131–137 | **134–137** |
| 2.2 power | 34–35 | **34–35** | 130–136 | **133–136** |
| 2.4 power (BT.1886) | 34–36 | **35–36** | 137–143 | **140–143** |

The lower number applies if the player blends codes, the higher one if it blends light.

1. **Bright, 8 px** separates 2.4 (140 or more) from the other two (137 or less).
2. **Dark, 8 px** separates sRGB (32) from the power curves (34 or more).
3. **If thick and thin bright lines give squares about 3 apart,** the player blends codes: use the lower numbers.

**What this can and cannot show.** It narrows down the whole chain: player, headset and lenses. It is not a measurement; neighbouring squares differ by only about 5–7% in light. Liking P, Q or R is a preference and does not show which curve the device applies. Both answers are useful; please keep them apart.

## YouTube test (25 s)

**Contents:** 0–5 s dark panel, 5–8 s bright lines, 8–13 s chart (sRGB code), 13–17 s rear view at the photon sphere, 17–21 s film start in motion, 21–25 s 14 r_g in motion. 30 fps, real renders.

**Source as uploaded:** HEVC Main 10, 7680 × 3840, 4:2:0, limited range, BT.709 primaries, matrix and transfer tag, spherical metadata V1 and V2, mono, no audio.

**What YouTube states** (support page 1722171, read on 2026-12-11): BT.709 is recommended for SDR; an sRGB transfer label is converted to BT.709; full range is converted to limited; 8K SDR at 24–30 fps is recommended at 80–160 Mbit/s. So **upload the BT.709-tagged file, never the sRGB-tagged one**: the page does not say whether "converted" means relabelled or recalculated.

**Procedure**
1. The owner uploads it as *unlisted* and waits until 8K (4320p) is offered. This can take hours.
2. Note the resolutions offered and the codec ("Stats for nerds").
3. Watch the local file and the YouTube version on the same device, same brightness, same resolution setting.

| Compare | Look at | Local | YouTube |
| --- | --- | --- | --- |
| Resolution | finest lines of row 2; small stars | | |
| Near-black | darkest visible square, row 1 | | |
| Brightness curve | rows 2 and 3 | | |
| Colour | chart: stars, warm giants, disk | | |
| Star colour | film start | | |
| Banding | three gradients at the bottom of the chart; rear view | | |
| Compression | moving stars at 17–21 s; disk texture at 21–25 s | | |
| 360° mode | does it open as a sphere | | |

If the owner later downloads YouTube's own version through YouTube Studio, put it in the same folder: `tools/cinema03_playback.py check` then measures its patches against the source.
