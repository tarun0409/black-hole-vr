# Playback test guide

How to find out what a headset, a player or YouTube does to our picture. Files: `renders/refinements/CINEMA-01/03/playback/` (made by `tools/cinema03_playback.py`). **Nothing has been tested on a device or uploaded.**

## Files

| File | Use |
| --- | --- |
| `calibration-7680x3840-10bit-mono-360.mp4` | the main test, if the headset plays 8K 10-bit |
| `calibration-7200x3600-8bit-mono-360.mp4` | the fallback, at Meta's recommended maximum size |
| `calibration-7680x3840-10bit-srgb-tag-mono-360.mp4` | identical samples with an sRGB label: does the player read labels? |
| `calibration-compact-3840x1920-8bit-mono-360.mp4` | small copy for a quick look; do not judge row 2 or 3 with it |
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
2. **Row 2:** squint or defocus until the lines blur. Which square disappears?
3. **Row 3:** the same.
4. **P, Q, R:** which do you *like* best for the film start, the rear view and the disk? Is any washed out or too dark?
5. With the sRGB-label copy: does anything look different?

**Reading rows 2 and 3.** They compare light with light, so they do not depend on taste:

| Display decodes as | Row 2 match | Row 3 match |
| --- | --- | --- |
| sRGB | 32–33 | 137 |
| 2.2 power | 35 | 136 |
| 2.4 power (BT.1886) | 36 | 143 |

Row 3 separates 2.4 from the other two. Row 2 separates sRGB from the power curves, but only by two or three squares.

**What this can and cannot show.** Rows 1–3 narrow down the response of the whole chain: player, headset and lenses. They are not a measurement. A player that resizes the picture in code values shifts the line rows; if row 3 gives less than 134, suspect this. Liking P, Q or R is a preference and does not show which curve the device applies. Both answers are useful; please keep them apart.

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
