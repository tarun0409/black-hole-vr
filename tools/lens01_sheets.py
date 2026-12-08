"""LENS-01/01 review sheets assembled from the recorded maps and production controls.

overview-sphere.jpg       One row per observer state: GPU and CPU-reference views of the labelled
                          source grid, the escape-direction error map, ray fates and the star catalogue,
                          all on the full observer sky (rows: polar angle from the outward radial
                          direction, 0 at the top; columns: azimuth).
production-controls.jpg   Native 512x256 crops of the frame centre: production D09-S1-R3 against
                          point-sampled time, space and both, and the centred-variable trial.
No rendering; run after lens01_maps.py, lens01_control.py and lens01_optics.py.
"""
from PIL import Image, ImageDraw

from lens01_gpu import OUT

MAPS = OUT / "maps"
PRODUCTION = OUT / "production"
STATES = [("fall", 60), ("fall", 14), ("static", 3.1), ("fall", 3.1), ("static", 2.1), ("fall", 2), ("fall", 1),
          ("fall", 0.75)]
COLUMNS = [(1, "GPU: source grid"), (8, "CPU quadrature: source grid"), (9, "Escape error (red = 1 px at 8K)"),
           (5, "Fates and disk hits"), (2, "Star catalogue")]


def board_tile(image, index, width=448, height=224):
    x, y = (index % 2) * width, (index // 2) * (height + 23) + 23
    return image.crop((x, y, x + width, y + height))


def overview():
    label_w, tile_w, tile_h, head = 150, 448, 224, 24
    sheet = Image.new("RGB", (label_w + len(COLUMNS) * tile_w, head + len(STATES) * (tile_h + 4)), (18, 20, 23))
    draw = ImageDraw.Draw(sheet)
    for j, (_, title) in enumerate(COLUMNS):
        draw.text((label_w + j * tile_w + 6, 6), title, fill="white")
    for i, (kind, r) in enumerate(STATES):
        board = Image.open(MAPS / f"sphere-{kind}-{r:g}.png").convert("RGB")
        y = head + i * (tile_h + 4)
        draw.text((8, y + tile_h // 2 - 12), f"{kind}\nr = {r:g} r_g", fill="white")
        for j, (index, _) in enumerate(COLUMNS):
            sheet.paste(board_tile(board, index), (label_w + j * tile_w, y))
    sheet.save(OUT / "overview-sphere.jpg", quality=90)


def controls():
    shots = ("cut-14rg", "photon-sphere", "interior-aft")
    columns = [("1080p", "S1-R3", "production"), ("1080p", "point-time", "zero shutter"),
               ("1080p", "point-space", "S0 (1 sample/pixel)"), ("1080p", "point-both", "S0 + zero shutter"),
               ("1080p", "centered", "centred-variable trial"), ("8k", "S1-R3", "8K production"),
               ("8k", "centered", "8K centred trial")]
    w, h, head = 512, 256, 24
    sheet = Image.new("RGB", (len(columns) * w, len(shots) * (h + head)), (18, 20, 23))
    draw = ImageDraw.Draw(sheet)
    for i, shot in enumerate(shots):
        y = i * (h + head)
        for j, (size, control, title) in enumerate(columns):
            path = PRODUCTION / f"{size}-{shot}-{control}-native.png"
            sheet.paste(Image.open(path).convert("RGB"), (j * w, y + head))
            draw.text((j * w + 6, y + 6), f"{shot}: {title}", fill="white")
    sheet.save(OUT / "production-controls.jpg", quality=92)


if __name__ == "__main__":
    overview()
    controls()
