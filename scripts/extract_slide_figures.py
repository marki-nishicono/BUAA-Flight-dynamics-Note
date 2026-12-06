"""Extract seven textbook figures from the original lecture PDFs with Poppler and Pillow."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SLIDES = ROOT.parent / "飞行力学王+王"
NOTES = ROOT.parent / "操作稳定性讲义"
PERFORMANCE = SLIDES / "第2章+飞机的飞行性能.pdf"
LONGITUDINAL = SLIDES / "第9章：飞机纵向动稳定性和动操纵性.pdf"
LATERAL = SLIDES / "第10章：飞机的横航向动稳定性和操纵性.pdf"

# Regions are measured on a preview 800 pixels wide, with origin at upper left.
# The landing slide's introductory sentence shares a row with the 飘落 label.
REGIONS = [
    (PERFORMANCE, 105, (64, 105, 731, 485), "ch03/fig03_18_landing_process", (64, 105, 380, 131)),
    (LONGITUDINAL, 18, (274, 20, 556, 288), "ch06/fig06_02_argand_short_period", None),
    (LONGITUDINAL, 60, (0, 58, 800, 560), "ch06/fig06_07_throttle_response_slide", None),
    (LATERAL, 6, (0, 0, 800, 600), "ch06/fig06_09_dutch_roll_motion", None),
    (LATERAL, 39, (0, 55, 800, 510), "ch06/fig06_11_rudder_response_slide", None),
    (NOTES / "4松杆杆力小结.pdf", 2, (352, 83, 780, 553), "ch07/fig07_01_elevator_tab_geometry", None),
    (NOTES / "5拉升横侧静稳定.pdf", 3, (158, 140, 632, 556), "ch07/fig07_03_pullup_geometry", None),
]


def extract(source, page, region, name, mask, work):
    prefix = work / "slide"
    run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "300",
         "-singlefile", "-png", str(source), str(prefix)], check=True)
    with Image.open(prefix.with_suffix(".png")) as page_image:
        scale = page_image.width / 800

        def pixels(box):
            return tuple(round(value * scale) for value in box)

        if mask:
            ImageDraw.Draw(page_image).rectangle(pixels(mask), fill="white")
        figure = page_image.crop(pixels(region)).convert("RGB")
    # Ignore barely visible scan noise when locating the outer ink bounds.
    ink = figure.convert("L").point(lambda value: 255 if value < 205 else 0).getbbox()
    if not ink:
        raise ValueError(f"Empty crop: {source}, page {page}")
    x0, y0, x1, y1 = ink
    bounds = (max(0, x0-2), max(0, y0-2), min(figure.width, x1+2), min(figure.height, y1+2))
    padded = ImageOps.expand(figure.crop(bounds), border=15, fill="white")
    target = ROOT / "figures" / (name + ".png")
    target.parent.mkdir(parents=True, exist_ok=True)
    padded.save(target, dpi=(300, 300))
    print(f"{target.name}  {padded.width} × {padded.height}")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        for item in REGIONS:
            extract(*item, Path(directory))
