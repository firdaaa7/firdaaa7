#!/usr/bin/env python3
"""
Animated ASCII Portrait Generator for GitHub Profile README.
Converts a portrait photograph into a smooth, lightweight, looping Pink & Black terminal ASCII GIF.
"""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

# Carefully calibrated ASCII density ramp (dark -> bright) for crisp facial readability
ASCII_RAMP = " .,:;i1tfLCG08@"

THEMES = {
    "pink": {
        "bg": (8, 6, 10),
        "border": (58, 22, 46),
        "header_text": (184, 152, 174),
        "dots": [(255, 46, 147), (255, 133, 192), (92, 42, 74)],
        "scan_boost": (1.5, 0.28, 0.92),
        "stops": [
            (0.00, (8, 6, 10)),
            (0.18, (48, 12, 34)),
            (0.44, (176, 30, 104)),
            (0.74, (255, 72, 165)),
            (1.00, (255, 214, 238)),
        ],
    },
    "cyber": {
        "bg": (7, 11, 20),
        "border": (22, 46, 68),
        "header_text": (148, 163, 184),
        "dots": [(0, 255, 156), (0, 245, 212), (56, 98, 128)],
        "scan_boost": (0.0, 1.0, 1.2),
        "stops": [
            (0.00, (7, 11, 20)),
            (0.16, (10, 36, 44)),
            (0.42, (0, 150, 108)),
            (0.74, (0, 245, 160)),
            (1.00, (120, 255, 245)),
        ],
    },
    "cyan": {
        "bg": (7, 11, 20),
        "border": (22, 46, 68),
        "header_text": (148, 163, 184),
        "dots": [(0, 245, 212), (56, 189, 248), (56, 98, 128)],
        "scan_boost": (0.0, 1.0, 1.3),
        "stops": [
            (0.00, (7, 11, 20)),
            (0.18, (10, 34, 52)),
            (0.45, (0, 158, 178)),
            (0.75, (0, 232, 224)),
            (1.00, (168, 255, 252)),
        ],
    },
}


def load_monospace_font(font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Locate a crisp system monospace font across Windows, macOS, and Linux."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Monaco.ttf",
        "/Library/Fonts/SF-Mono-Bold.otf",
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/CascadiaMono.ttf",
        "C:/Windows/Fonts/lucon.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, font_size)
            except OSError:
                continue
    return ImageFont.load_default()


def measure_char_cell(font: ImageFont.ImageFont) -> tuple[int, int]:
    """Measure exact pixel dimensions of a single monospace character cell."""
    bbox = font.getbbox("M")
    char_w = max(1, bbox[2] - bbox[0])
    char_h = max(1, int((bbox[3] - bbox[1]) * 1.28))
    return char_w, char_h


def build_color_lut(theme_cfg: dict) -> np.ndarray:
    """Build a 256-entry RGB lookup table from theme color stops."""
    lut = np.zeros((256, 3), dtype=np.uint8)
    stops = theme_cfg["stops"]
    positions = np.array([s[0] for s in stops])
    colors = np.array([s[1] for s in stops], dtype=np.float32)

    for i in range(256):
        t = i / 255.0
        for j in range(len(stops) - 1):
            if positions[j] <= t <= positions[j + 1]:
                local_t = (t - positions[j]) / (positions[j + 1] - positions[j])
                rgb = colors[j] * (1.0 - local_t) + colors[j + 1] * local_t
                lut[i] = np.clip(rgb, 0, 255).astype(np.uint8)
                break
    return lut


def build_shared_palette(lut: np.ndarray, theme_cfg: dict) -> Image.Image:
    """Create a fixed 64-color palette image so frames compress cleanly without flicker."""
    bg = theme_cfg["bg"]
    palette_colors: list[tuple[int, int, int]] = [
        bg,
        theme_cfg["border"],
        theme_cfg["header_text"],
        *theme_cfg["dots"],
    ]
    for idx in np.linspace(0, 255, 58, dtype=int):
        palette_colors.append(tuple(int(v) for v in lut[idx]))

    flat_palette: list[int] = []
    for r, g, b in palette_colors[:256]:
        flat_palette.extend([r, g, b])
    while len(flat_palette) < 768:
        flat_palette.extend(bg)

    pal_img = Image.new("P", (1, 1))
    pal_img.putpalette(flat_palette)
    return pal_img


def preprocess_portrait(image_path: Path, cols: int, char_w: int, char_h: int) -> np.ndarray:
    """Load, orient, enhance, and aspect-accurately downsample portrait to ASCII grid."""
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img).convert("L")

    img = ImageOps.autocontrast(img, cutoff=1.5)
    img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=145, threshold=3))

    orig_w, orig_h = img.size
    rows = max(20, int(round(cols * (orig_h / orig_w) * (char_w / char_h))))

    resized = img.resize((cols, rows), Image.Resampling.LANCZOS)
    lum = np.asarray(resized, dtype=np.float32) / 255.0
    lum = np.power(np.clip(lum, 0.0, 1.0), 0.92)

    yy, xx = np.mgrid[0:rows, 0:cols]
    ny = (yy / max(1, rows - 1)) * 2.0 - 1.0
    nx = (xx / max(1, cols - 1)) * 2.0 - 1.0
    dist = np.sqrt((nx * 0.98) ** 2 + ((ny - 0.06) * 0.92) ** 2)
    vignette = np.clip(1.16 - 0.62 * (dist ** 2.1), 0.08, 1.0)
    top_fade = np.clip((yy / (rows * 0.16)), 0.32, 1.0)

    return np.clip(lum * vignette * top_fade, 0.0, 1.0)


def draw_terminal_chrome(
    canvas: Image.Image,
    header_h: int,
    padding: int,
    cursor_on: bool,
    header_font: ImageFont.ImageFont,
    theme_cfg: dict,
) -> None:
    """Render a minimal futuristic terminal header and border around the ASCII portrait."""
    draw = ImageDraw.Draw(canvas)
    w, h = canvas.size
    border = theme_cfg["border"]

    draw.rounded_rectangle([(1, 1), (w - 2, h - 2)], radius=10, outline=border, width=2)
    draw.line([(2, header_h), (w - 3, header_h)], fill=border, width=1)

    dot_y = header_h // 2
    for idx, color in enumerate(theme_cfg["dots"]):
        cx = padding + 4 + idx * 13
        draw.ellipse([(cx - 3, dot_y - 3), (cx + 3, dot_y + 3)], fill=color)

    label = "firdaaa7@portfolio:~/portrait.ascii" + (" _" if cursor_on else "  ")
    draw.text((padding + 48, dot_y - 6), label, font=header_font, fill=theme_cfg["header_text"])


def render_animated_ascii_gif(
    input_path: Path,
    output_path: Path,
    cols: int = 72,
    frames: int = 24,
    font_size: int = 10,
    duration_ms: int = 75,
    theme: str = "pink",
) -> None:
    """Generate a seamless animated ASCII portrait GIF."""
    theme_cfg = THEMES[theme]
    bg_color = theme_cfg["bg"]
    scan_r, scan_g, scan_b = theme_cfg["scan_boost"]

    font = load_monospace_font(font_size)
    header_font = load_monospace_font(max(9, font_size))
    char_w, char_h = measure_char_cell(font)

    base_lum = preprocess_portrait(input_path, cols, char_w, char_h)
    rows, cols = base_lum.shape
    lut = build_color_lut(theme_cfg)
    shared_palette = build_shared_palette(lut, theme_cfg)

    padding = 14
    header_h = 28
    grid_w = cols * char_w
    grid_h = rows * char_h
    canvas_w = grid_w + padding * 2
    canvas_h = grid_h + header_h + padding * 2

    rng = np.random.default_rng(42)
    shimmer_mask = (rng.random((rows, cols)) < 0.022) & (base_lum > 0.20) & (base_lum < 0.84)
    shimmer_phase = rng.uniform(0.0, 2.0 * math.pi, size=(rows, cols))

    y_norm = np.linspace(0.0, 1.0, rows, endpoint=False)[:, None]
    ramp_len = len(ASCII_RAMP)

    crt_mask = np.ones((canvas_h, canvas_w, 1), dtype=np.float32)
    crt_mask[header_h + 1 :: 2, :, :] = 0.94

    glyph_masks: dict[int, np.ndarray] = {}
    gh, gw = char_h + 2, char_w + 2
    for idx, ch in enumerate(ASCII_RAMP):
        if idx == 0:
            continue
        tmp = Image.new("L", (gw, gh), 0)
        d = ImageDraw.Draw(tmp)
        d.text((0, 0), ch, font=font, fill=255)
        glyph_masks[idx] = np.asarray(tmp, dtype=np.float32) / 255.0

    rendered_frames: list[Image.Image] = []

    for f_idx in range(frames):
        phase = f_idx / frames

        wave = 0.055 * np.cos(2.0 * math.pi * (y_norm - phase))
        scan_dist = np.abs(((y_norm - phase + 0.5) % 1.0) - 0.5)
        scan_beam = 0.15 * np.exp(-((scan_dist / 0.045) ** 2))

        frame_lum = np.clip(base_lum + wave + scan_beam, 0.0, 1.0)

        shimmer_offset = np.where(
            shimmer_mask,
            np.round(np.sin(2.0 * math.pi * phase + shimmer_phase)).astype(np.int32),
            0,
        )

        canvas_arr = np.empty((canvas_h, canvas_w, 3), dtype=np.float32)
        canvas_arr[:, :, 0] = bg_color[0]
        canvas_arr[:, :, 1] = bg_color[1]
        canvas_arr[:, :, 2] = bg_color[2]

        scan_px_y = header_h + padding + int(phase * grid_h)
        for dy in (-2, -1, 0, 1, 2):
            sy = scan_px_y + dy
            if header_h + 2 < sy < canvas_h - 4:
                boost = max(0, 16 - abs(dy) * 5)
                canvas_arr[sy, padding : canvas_w - padding, 0] = np.minimum(
                    255.0, canvas_arr[sy, padding : canvas_w - padding, 0] + boost * scan_r
                )
                canvas_arr[sy, padding : canvas_w - padding, 1] = np.minimum(
                    255.0, canvas_arr[sy, padding : canvas_w - padding, 1] + boost * scan_g
                )
                canvas_arr[sy, padding : canvas_w - padding, 2] = np.minimum(
                    255.0, canvas_arr[sy, padding : canvas_w - padding, 2] + boost * scan_b
                )

        indices = np.clip(
            np.floor(frame_lum * (ramp_len - 1)).astype(np.int32) + shimmer_offset,
            0,
            ramp_len - 1,
        )
        color_indices = np.clip((frame_lum * 255.0).astype(np.int32), 0, 255)

        for r in range(rows):
            py = header_h + padding + r * char_h
            for c in range(cols):
                idx = int(indices[r, c])
                if idx == 0:
                    continue
                px = padding + c * char_w
                alpha = glyph_masks[idx]
                rgb = lut[color_indices[r, c]]
                y2 = min(canvas_h, py + gh)
                x2 = min(canvas_w, px + gw)
                ah = y2 - py
                aw = x2 - px
                a = alpha[:ah, :aw, None]
                canvas_arr[py:y2, px:x2, :] = canvas_arr[py:y2, px:x2, :] * (1.0 - a) + rgb[None, None, :] * a

        canvas = Image.fromarray(np.clip(canvas_arr, 0, 255).astype(np.uint8), mode="RGB")
        glow = canvas.filter(ImageFilter.GaussianBlur(radius=1.0))
        glow_arr = np.asarray(glow, dtype=np.float32)
        blended = np.clip((canvas_arr + 0.22 * glow_arr) * crt_mask, 0, 255).astype(np.uint8)
        frame_img = Image.fromarray(blended, mode="RGB")

        cursor_on = (f_idx % (frames // 2)) < (frames // 4)
        draw_terminal_chrome(frame_img, header_h, padding, cursor_on, header_font, theme_cfg)

        quantized = frame_img.quantize(palette=shared_palette, dither=Image.Dither.NONE)
        rendered_frames.append(quantized)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    rendered_frames[0].save(
        output_path,
        save_all=True,
        append_images=rendered_frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
    )
    size_kb = output_path.stat().st_size / 1024
    print(f"Saved animated ASCII portrait ({theme}) -> {output_path} ({canvas_w}x{canvas_h}px, {frames} frames, {size_kb:.1f} KB)")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate an animated ASCII portrait GIF for GitHub README.")
    parser.add_argument("--input", "-i", type=Path, required=True, help="Path to source portrait image.")
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("assets/ascii-portrait.gif"),
        help="Output GIF path (default: assets/ascii-portrait.gif).",
    )
    parser.add_argument("--cols", type=int, default=72, help="ASCII character width (default: 72).")
    parser.add_argument("--frames", type=int, default=24, help="Total animation frames (default: 24).")
    parser.add_argument("--font-size", type=int, default=10, help="Monospace font size in px (default: 10).")
    parser.add_argument("--duration", type=int, default=75, help="Frame delay in ms (default: 75).")
    parser.add_argument(
        "--theme",
        choices=["pink", "cyber", "cyan"],
        default="pink",
        help="Color palette: 'pink' (pink & black), 'cyber' (neon green + cyan), or 'cyan'.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    render_animated_ascii_gif(
        input_path=args.input,
        output_path=args.output,
        cols=args.cols,
        frames=args.frames,
        font_size=args.font_size,
        duration_ms=args.duration,
        theme=args.theme,
    )
