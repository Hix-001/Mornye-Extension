#!/usr/bin/env python3
"""Fetch and generate crisp, high-contrast 512x512 store icons for all Mornye extensions."""

import io
import json
import urllib.parse
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ICONS_DIR = ROOT / "icons"
ICONS_DIR.mkdir(exist_ok=True)


def fetch_wiki_thumb(filename, width=1280):
    api_url = (
        f"https://commons.wikimedia.org/w/api.php?action=query&titles=File:"
        f"{urllib.parse.quote(filename)}&prop=imageinfo&iiprop=url&iiurlwidth={width}&format=json"
    )
    req = urllib.request.Request(api_url, headers={"User-Agent": "MornyeBot/2.0 (contact@zarz.moe)"})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        for p in data["query"]["pages"].values():
            if "imageinfo" in p:
                thumb_url = p["imageinfo"][0].get("thumburl") or p["imageinfo"][0].get("url")
                if thumb_url:
                    req_img = urllib.request.Request(thumb_url, headers={"User-Agent": "MornyeBot/2.0"})
                    with urllib.request.urlopen(req_img) as img_resp:
                        return Image.open(io.BytesIO(img_resp.read()))
    raise RuntimeError(f"Could not fetch thumbnail for {filename}")


def create_squircle_mask(size=512, radius=112):
    mask = Image.new("L", (size * 4, size * 4), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size * 4, size * 4), radius=radius * 4, fill=255)
    return mask.resize((size, size), Image.Resampling.LANCZOS)


def fit_glyph(glyph, canvas_size=512, max_dim=350, color=(255, 255, 255)):
    glyph = glyph.convert("RGBA")
    alpha = glyph.split()[-1]
    bbox = alpha.getbbox()
    if bbox:
        alpha = alpha.crop(bbox)
    w, h = alpha.size
    scale = min(max_dim / w, max_dim / h)
    new_w, new_h = max(1, int(w * scale)), max(1, int(h * scale))
    alpha_resized = alpha.resize((new_w, new_h), Image.Resampling.LANCZOS)

    colored = Image.new("RGBA", (new_w, new_h), color + (255,))
    colored.putalpha(alpha_resized)

    layer = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    ox = (canvas_size - new_w) // 2
    oy = (canvas_size - new_h) // 2
    layer.paste(colored, (ox, oy), colored)
    return layer


def make_tile_icon(bg_color, glyph_img=None, glyph_color=(255, 255, 255), max_dim=340, radius=112, full_img=None):
    canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    tile = Image.new("RGBA", (512, 512), bg_color)
    mask = create_squircle_mask(512, radius=radius)
    canvas.paste(tile, (0, 0), mask)

    if full_img is not None:
        layer = fit_into_square(full_img, 512, padding=56)
        canvas.alpha_composite(layer)
    elif glyph_img is not None:
        glyph_layer = fit_glyph(glyph_img, canvas_size=512, max_dim=max_dim, color=glyph_color)
        canvas.alpha_composite(glyph_layer)
    return canvas


def fit_into_square(img, target_size=512, padding=24):
    img = img.convert("RGBA")
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    max_dim = target_size - (padding * 2)
    w, h = img.size
    scale = min(max_dim / w, max_dim / h)
    new_w, new_h = max(1, int(w * scale)), max(1, int(h * scale))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    offset_x = (target_size - new_w) // 2
    offset_y = (target_size - new_h) // 2
    canvas.paste(resized, (offset_x, offset_y), resized)
    return canvas


def main():
    print("Generating high-quality 512x512 store icons for all 14 providers...")

    # 1. Spotify Web
    sp_src = ICONS_DIR / "spotify-web.png"
    if sp_src.exists():
        fit_into_square(Image.open(sp_src), 512, padding=20).save(sp_src, "PNG", optimize=True)
        print("[+] spotify-web.png")

    # 2. Amazon Music: Amazon cyan mark on deep navy squircle
    amz_img = fetch_wiki_thumb("Amazon_Music_logo.svg", width=1280)
    amz_icon = make_tile_icon((14, 22, 34, 255), amz_img, glyph_color=(0, 168, 225), max_dim=400)
    amz_icon.save(ICONS_DIR / "amazon.png", "PNG", optimize=True)
    print("[+] amazon.png")

    # 3. Apple Music
    apple_src = ICONS_DIR / "apple-music.png"
    if apple_src.exists():
        fit_into_square(Image.open(apple_src), 512, padding=0).save(apple_src, "PNG", optimize=True)
        print("[+] apple-music.png")

    # 4. SoundCloud: Signature orange squircle with white cloud
    sc_full = fetch_wiki_thumb("Soundcloud_logo.svg", width=2000).convert("RGBA")
    sc_cloud = sc_full.crop((0, 0, int(sc_full.width * 0.262), sc_full.height))
    sc_icon = make_tile_icon((255, 85, 0, 255), sc_cloud, glyph_color=(255, 255, 255), max_dim=380)
    sc_icon.save(ICONS_DIR / "soundcloud.png", "PNG", optimize=True)
    print("[+] soundcloud.png")

    # 5. YouTube Music
    ytm_img = fetch_wiki_thumb("Youtube_Music_icon.svg", width=1024)
    fit_into_square(ytm_img, 512, padding=20).save(ICONS_DIR / "ytmusic-spotiflac.png", "PNG", optimize=True)
    print("[+] ytmusic-spotiflac.png")

    # 6. Deezer: Purple heart waveform on dark squircle
    dz_img = fetch_wiki_thumb("Deezer_New_Icon.svg", width=1024)
    dz_icon = make_tile_icon((20, 16, 28, 255), dz_img, glyph_color=(162, 52, 253), max_dim=350)
    dz_icon.save(ICONS_DIR / "deezer.png", "PNG", optimize=True)
    print("[+] deezer.png")

    # 7. Qobuz: White 'qbz' monogram extracted from luminance on sleek dark navy squircle
    qb_raw = fetch_wiki_thumb("Qobuz_qbz_icon.svg", width=1280).convert("LA")
    l_chan, a_chan = qb_raw.split()
    # Keep only the white foreground text inside the black rounded square
    l_bbox = l_chan.point(lambda p: 255 if p > 128 else 0).getbbox()
    qb_glyph_alpha = l_chan.crop(l_bbox) if l_bbox else l_chan
    qb_glyph = Image.new("RGBA", qb_glyph_alpha.size, (255, 255, 255, 255))
    qb_glyph.putalpha(qb_glyph_alpha)
    qb_icon = make_tile_icon((12, 16, 24, 255), qb_glyph, glyph_color=(255, 255, 255), max_dim=380)
    qb_icon.save(ICONS_DIR / "qobuz-web.png", "PNG", optimize=True)
    print("[+] qobuz-web.png")

    # 8. Tidal: White diamonds on sleek dark squircle
    td_full = fetch_wiki_thumb("Tidal_(service)_logo.svg", width=2000).convert("RGBA")
    td_diamonds = td_full.crop((0, 0, int(td_full.width * 0.21), td_full.height))
    td_icon = make_tile_icon((10, 10, 12, 255), td_diamonds, glyph_color=(255, 255, 255), max_dim=360)
    td_icon.save(ICONS_DIR / "tidal-web.png", "PNG", optimize=True)
    print("[+] tidal-web.png")

    # 9-11. K-Music providers
    for id_name in ("bugs-music", "melon-music", "genie-music"):
        p = ICONS_DIR / f"{id_name}.png"
        if p.exists():
            fit_into_square(Image.open(p), 512, padding=0).save(p, "PNG", optimize=True)
            print(f"[+] {id_name}.png")

    # 12. JioSaavn
    jio_full = fetch_wiki_thumb("JioSaavn_Logo.svg", width=1024).convert("RGBA")
    jio_icon = jio_full.crop((0, 0, jio_full.height, jio_full.height))
    fit_into_square(jio_icon, 512, padding=0).save(ICONS_DIR / "jiosaavn.png", "PNG", optimize=True)
    print("[+] jiosaavn.png")

    # 13. Beatport: Electric green monogram on dark squircle
    bp_raw = fetch_wiki_thumb("Beatport_2021.svg", width=1500).convert("RGBA")
    bp_monogram = bp_raw.crop((0, 0, int(bp_raw.width * 0.22), bp_raw.height))
    bp_icon = make_tile_icon((2, 10, 6, 255), bp_monogram, glyph_color=(1, 255, 149), max_dim=350)
    bp_icon.save(ICONS_DIR / "beatport.png", "PNG", optimize=True)
    print("[+] beatport.png")

    # 14. Jellyfin: Gradient triangle mark on dark navy squircle
    jf_raw = fetch_wiki_thumb("Jellyfin_-_icon-transparent.svg", width=1024)
    jf_icon = make_tile_icon((10, 14, 28, 255), full_img=jf_raw)
    jf_icon.save(ICONS_DIR / "jellyfin.png", "PNG", optimize=True)
    print("[+] jellyfin.png")

    print("\nAll 14 store icons successfully generated and optimized!")


if __name__ == "__main__":
    main()
