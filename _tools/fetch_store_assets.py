"""Download store art for the Lucuxis site and convert it to web-ready images.

Run from the repository root with Python 3.11+ and Pillow:

    python -P _tools/fetch_store_assets.py steam <steam-app-id> <site-id> [--shots 4] [--pick 1,2,5,6]
    python -P _tools/fetch_store_assets.py play <android-package> <site-id> [--shots 6]
    python -P _tools/fetch_store_assets.py brand <path-to-1024px-logo.png> [--hero <background image>]

<site-id> is the game's folder name on the site, for example "nohesitation".
Images are written to assets/img/games/<site-id>/:

    Steam:  capsule.webp, shot-N.webp (1600 px), shot-N-sm.webp (800 px), og.jpg (1200x630)
    Play:   icon.webp (256 px), icon-512.webp, shot-N.webp (720 px), shot-N-sm.webp (360 px),
            promo.webp + promo-sm.webp (first landscape image, if any), og.jpg (1200x630)
    brand:  assets/img/brand/logo-plate.png, icon-192.png, icon-512.png, og-home.jpg,
            favicon.ico and apple-touch-icon.png in the repository root

The store texts (short descriptions in English and Turkish) are printed so they can be
copied into _data/games.yml. Raw downloads go to a new temporary folder (or --tmp).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
GAMES_DIR = ROOT / "assets" / "img" / "games"
BRAND_DIR = ROOT / "assets" / "img" / "brand"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)
BACKGROUND = (10, 10, 13)
PLATE_BOX = (107, 380, 917, 644)  # the light plate with the wordmark in the 1024 px logo


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.8"})
    with urllib.request.urlopen(request, timeout=40) as response:
        return response.read()


def download(url: str, folder: Path, name: str) -> Path:
    target = folder / name
    target.write_bytes(fetch(url))
    return target


def resize_to_width(image: Image.Image, width: int) -> Image.Image:
    if image.width <= width:
        return image.copy()
    height = round(image.height * width / image.width)
    return image.resize((width, height), Image.Resampling.LANCZOS)


def save_webp(image: Image.Image, path: Path, quality: int = 80) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "RGBA" if image.mode in ("RGBA", "LA", "P") else "RGB"
    image.convert(mode).save(path, "WEBP", quality=quality, method=6)
    print(f"  wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")


def cover_crop(image: Image.Image, width: int, height: int) -> Image.Image:
    """Scale and center-crop to exactly width x height."""
    scale = max(width / image.width, height / image.height)
    resized = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def save_jpeg(image: Image.Image, path: Path, quality: int = 82) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, "JPEG", quality=quality, optimize=True, progressive=True)
    print(f"  wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")


def rounded(image: Image.Image, radius: int) -> Image.Image:
    image = image.convert("RGBA")
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, image.width - 1, image.height - 1), radius=radius, fill=255)
    image.putalpha(mask)
    return image


def average_color(image: Image.Image) -> tuple[int, int, int]:
    return image.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))


def glow_layer(size: tuple[int, int], color: tuple[int, int, int], box: tuple[int, int, int, int], blur: int) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(box, fill=(*color, 150))
    return layer.filter(ImageFilter.GaussianBlur(blur))


# ---------------------------------------------------------------- Steam


def steam(appid: str, site_id: str, shots: int, pick: list[int] | None, tmp: Path) -> None:
    details = {}
    for language in ("english", "turkish"):
        payload = json.loads(fetch(f"https://store.steampowered.com/api/appdetails?appids={appid}&l={language}&cc=us"))
        entry = payload.get(str(appid), {})
        if not entry.get("success"):
            sys.exit(f"Steam app {appid} was not found.")
        details[language] = entry["data"]
    data = details["english"]
    out = GAMES_DIR / site_id
    print(f"{data['name']} -> {out.relative_to(ROOT)}")

    header_url = data["header_image"].split("?")[0]
    try:
        capsule_path = download(header_url.replace("/header.jpg", "/header_2x.jpg"), tmp, f"steam-{appid}-capsule.jpg")
    except OSError:
        capsule_path = download(header_url, tmp, f"steam-{appid}-capsule.jpg")
    save_webp(Image.open(capsule_path), out / "capsule.webp", quality=84)

    screenshots = data.get("screenshots", [])
    indexes = pick or list(range(1, min(shots, len(screenshots)) + 1))
    for number, index in enumerate(indexes, start=1):
        url = screenshots[index - 1]["path_full"].split("?")[0]
        image = Image.open(download(url, tmp, f"steam-{appid}-shot-{index}.jpg"))
        save_webp(resize_to_width(image, 1600), out / f"shot-{number}.webp")
        save_webp(resize_to_width(image, 800), out / f"shot-{number}-sm.webp", quality=78)
        if number == 1:
            save_jpeg(cover_crop(image, 1200, 630), out / "og.jpg")

    print("\n  release:", data.get("release_date", {}).get("date"))
    print("  en:", data.get("short_description"))
    print("  tr:", details["turkish"].get("short_description"))


# ---------------------------------------------------------------- Google Play


def play_page(package: str, language: str) -> str:
    country = "tr" if language == "tr" else "us"
    return fetch(f"https://play.google.com/store/apps/details?id={package}&hl={language}&gl={country}").decode("utf-8")


def meta(page: str, name: str) -> str:
    match = re.search(rf'<meta[^>]+(?:property|name)="{name}"[^>]+content="([^"]*)"', page)
    return html.unescape(match.group(1)) if match else ""


def play_screenshots(page: str) -> list[str]:
    found = []
    for tag in re.findall(r"<img[^>]+>", page):
        alt = re.search(r'alt="([^"]*)"', tag)
        src = re.search(r'src="(https://play-lh\.googleusercontent\.com/[^"=]+)', tag)
        if alt and src and "screenshot" in alt.group(1).lower() and src.group(1) not in found:
            found.append(src.group(1))
    return found


def phone_card(image: Image.Image, height: int) -> Image.Image:
    width = round(image.width * height / image.height)
    screen = rounded(image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS), 26)
    frame = Image.new("RGBA", (width + 16, height + 16), (0, 0, 0, 0))
    ImageDraw.Draw(frame).rounded_rectangle((0, 0, frame.width - 1, frame.height - 1), radius=34, fill=(22, 22, 28, 255))
    frame.alpha_composite(screen, (8, 8))
    return frame


def play(package: str, site_id: str, shots: int, tmp: Path) -> None:
    page = play_page(package, "en")
    page_tr = play_page(package, "tr")
    out = GAMES_DIR / site_id
    title = meta(page, "og:title").replace(" - Apps on Google Play", "")
    print(f"{title} -> {out.relative_to(ROOT)}")

    icon_base = meta(page, "og:image").split("=")[0]
    if not icon_base:
        sys.exit("Could not find the app icon on the Google Play page.")
    icon = Image.open(download(f"{icon_base}=s512", tmp, f"play-{site_id}-icon.png"))
    save_webp(icon, out / "icon-512.webp", quality=88)
    save_webp(icon.resize((256, 256), Image.Resampling.LANCZOS), out / "icon.webp", quality=88)

    urls = play_screenshots(page)
    if not urls:
        sys.exit("Could not find screenshots on the Google Play page.")
    portrait, promo = [], None
    for index, url in enumerate(urls, start=1):
        image = Image.open(download(f"{url}=s0", tmp, f"play-{site_id}-shot-{index}.png"))
        if image.width > image.height:
            if promo is None:
                promo = image
            continue
        if len(portrait) < shots:
            portrait.append(image)

    for number, image in enumerate(portrait, start=1):
        save_webp(resize_to_width(image, 720), out / f"shot-{number}.webp")
        save_webp(resize_to_width(image, 360), out / f"shot-{number}-sm.webp", quality=78)
    if promo is not None:
        save_webp(resize_to_width(promo, 1600), out / "promo.webp")
        save_webp(resize_to_width(promo, 800), out / "promo-sm.webp", quality=78)

    if promo is not None:
        save_jpeg(cover_crop(promo, 1200, 630), out / "og.jpg")
    else:
        canvas = Image.new("RGBA", (1200, 630), (*BACKGROUND, 255))
        canvas.alpha_composite(glow_layer(canvas.size, average_color(icon), (-80, -60, 760, 700), 120))
        canvas.alpha_composite(rounded(icon.convert("RGB").resize((300, 300), Image.Resampling.LANCZOS), 68), (110, 165))
        for offset, image in zip((540, 860), portrait[:2]):
            canvas.alpha_composite(phone_card(image, 540), (offset, 45))
        save_jpeg(canvas, out / "og.jpg")

    print(f"\n  {len(portrait)} portrait screenshots" + (", 1 landscape promo" if promo is not None else ""))
    print("  en:", meta(page, "description"))
    print("  tr:", meta(page_tr, "description"))


# ---------------------------------------------------------------- brand


def brand(logo_path: Path, hero: Path) -> None:
    logo = Image.open(logo_path).convert("RGB")
    if logo.size != (1024, 1024):
        logo = logo.resize((1024, 1024), Image.Resampling.LANCZOS)
    BRAND_DIR.mkdir(parents=True, exist_ok=True)

    plate = logo.crop(PLATE_BOX)
    plate_small = resize_to_width(plate, 420)
    plate_small.save(BRAND_DIR / "logo-plate.png", optimize=True)
    print(f"  wrote {(BRAND_DIR / 'logo-plate.png').relative_to(ROOT)}")

    for size in (192, 512):
        path = BRAND_DIR / f"icon-{size}.png"
        logo.resize((size, size), Image.Resampling.LANCZOS).save(path, optimize=True)
        print(f"  wrote {path.relative_to(ROOT)}")
    logo.resize((180, 180), Image.Resampling.LANCZOS).save(ROOT / "apple-touch-icon.png", optimize=True)
    logo.save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("  wrote apple-touch-icon.png, favicon.ico")

    canvas = cover_crop(Image.open(hero).convert("RGB"), 1200, 630) if hero.exists() else Image.new("RGB", (1200, 630), BACKGROUND)
    shade = Image.new("L", (1200, 1))
    for x in range(1200):
        shade.putpixel((x, 0), round(225 - 150 * x / 1199))
    overlay = Image.new("RGBA", (1200, 630), (*BACKGROUND, 0))
    overlay.putalpha(shade.resize((1200, 630)))
    canvas = canvas.convert("RGBA")
    canvas.alpha_composite(overlay)
    badge = resize_to_width(plate, 560).convert("RGBA")
    canvas.alpha_composite(badge, (80, (630 - badge.height) // 2))
    save_jpeg(canvas, BRAND_DIR / "og-home.jpg")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", choices=("steam", "play", "brand"))
    parser.add_argument("store_id", help="Steam app id, Android package name, or the logo path for 'brand'")
    parser.add_argument("site_id", nargs="?", help="folder name of the game on the site")
    parser.add_argument("--shots", type=int, default=None, help="number of screenshots to keep")
    parser.add_argument("--pick", help="Steam only: comma separated screenshot numbers, for example 1,3,4,6")
    parser.add_argument("--tmp", type=Path, help="folder for the raw downloads (default: a new temporary folder)")
    parser.add_argument(
        "--hero",
        type=Path,
        default=GAMES_DIR / "nohesitation" / "shot-4.webp",
        help="brand only: background image for og-home.jpg",
    )
    args = parser.parse_args()

    if args.source == "brand":
        brand(Path(args.store_id), args.hero)
        return
    if not args.site_id or not re.fullmatch(r"[a-z0-9-]+", args.site_id):
        parser.error("give the site id as lowercase letters, digits or dashes, for example nohesitation")

    tmp = args.tmp or Path(tempfile.mkdtemp(prefix="lucuxis-assets-"))
    tmp.mkdir(parents=True, exist_ok=True)
    print(f"raw downloads: {tmp}")
    if args.source == "steam":
        pick = [int(part) for part in args.pick.split(",")] if args.pick else None
        steam(args.store_id, args.site_id, args.shots or 4, pick, tmp)
    else:
        play(args.store_id, args.site_id, args.shots or 6, tmp)


if __name__ == "__main__":
    main()
