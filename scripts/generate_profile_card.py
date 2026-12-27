#!/usr/bin/env python3
"""
Animated ASCII Terminal Profile Card Generator for GitHub Profile README.
Generates a seamless Pink & Black neon-terminal GIF where USER, NAME, ROLE,
FOCUS, MINDSET, and STATUS animate with ASCII character shimmer and scanline wave.
"""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Pink & Black Sleek Terminal Palette
BG_COLOR = (8, 6, 10)
BORDER_COLOR = (58, 22, 46)
HEADER_TEXT = (184, 152, 174)
PROMPT_COLOR = (255, 133, 198)
KEY_COLOR = (255, 46, 147)
SEP_COLOR = (224, 96, 168)
VAL_COLOR = (252, 232, 244)
VAL_GLOW = (255, 186, 226)
DIM_ASCII = (68, 22, 48)
WAVE_BRIGHT = (255, 72, 165)
WAVE_MID = (196, 38, 118)
WAVE_DIM = (68, 22, 48)

SCRAMBLE_CHARS = "@#$%&*+=/:;01<>~^"
WAVE_RAMP = " .:-=+*#%@#*+=-:. "

PROFILE_FIELDS = [
    ("USER", "firdaaa7"),
    ("NAME", "Firdausy Ilmi Febiyanti"),
    ("ROLE", "Informatics Student"),
    ("FOCUS", "Web Dev & Cybersecurity"),
    ("MINDSET", "Build cleanly. Inspect deeply."),
    ("STATUS", "Learning & exploring..."),
]


def load_monospace_font(font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/consola.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, font_size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_palette() -> Image.Image:
    """Create a cohesive 96-color Pink & Black palette matching ascii-portrait.gif."""
    colors: list[tuple[int, int, int]] = [
        BG_COLOR,
        BORDER_COLOR,
        HEADER_TEXT,
        PROMPT_COLOR,
        KEY_COLOR,
        SEP_COLOR,
        VAL_COLOR,
        VAL_GLOW,
        DIM_ASCII,
        WAVE_BRIGHT,
        WAVE_MID,
        WAVE_DIM,
        (92, 42, 74),
    ]
    stops = [
        (0.00, BG_COLOR),
        (0.22, (48, 12, 34)),
        (0.50, (186, 32, 110)),
        (0.78, (255, 84, 174)),
        (1.00, (255, 226, 244)),
    ]
    pos = np.array([s[0] for s in stops])
    cols = np.array([s[1] for s in stops], dtype=np.float32)
    for t in np.linspace(0.0, 1.0, 83):
        for j in range(len(stops) - 1):
            if pos[j] <= t <= pos[j + 1]:
                lt = (t - pos[j]) / (pos[j + 1] - pos[j])
                rgb = np.clip(cols[j] * (1.0 - lt) + cols[j + 1] * lt, 0, 255).astype(int)
                colors.append((int(rgb[0]), int(rgb[1]), int(rgb[2])))
                break

    flat: list[int] = []
    for r, g, b in colors[:256]:
        flat.extend([r, g, b])
    while len(flat) < 768:
        flat.extend(BG_COLOR)

    pal = Image.new("P", (1, 1))
    pal.putpalette(flat)
    return pal


def blend_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] * (1.0 - t) + c2[0] * t),
        int(c1[1] * (1.0 - t) + c2[1] * t),
        int(c1[2] * (1.0 - t) + c2[2] * t),
    )


def render_profile_card_gif(
    output_path: Path,
    width: int = 560,
    height: int = 344,
    frames: int = 36,
    duration_ms: int = 75,
) -> None:
    font_main = load_monospace_font(15)
    font_small = load_monospace_font(12)
    font_header = load_monospace_font(11)

    bbox = font_main.getbbox("M")
    cw = max(1, bbox[2] - bbox[0])

    w_user = int(font_small.getlength("firdaaa7@portfolio"))
    w_tilde = int(font_small.getlength(":~$ "))

    header_h = 30
    pad_x = 20
    shared_palette = build_palette()

    crt_mask = np.ones((height, width, 1), dtype=np.float32)
    crt_mask[header_h + 1 :: 2, :, :] = 0.94

    rng = np.random.default_rng(77)
    char_seeds = rng.integers(0, len(SCRAMBLE_CHARS), size=(len(PROFILE_FIELDS), 48))

    rendered_frames: list[Image.Image] = []

    for f_idx in range(frames):
        phase = f_idx / frames
        canvas = Image.new("RGB", (width, height), BG_COLOR)
        draw = ImageDraw.Draw(canvas)

        # Sweeping vertical pink scanline glow across body
        body_h = height - header_h - 16
        scan_y = header_h + 8 + phase * body_h
        for dy in range(-10, 11):
            sy = int(scan_y) + dy
            if header_h + 2 < sy < height - 4:
                strength = math.exp(-((dy / 4.5) ** 2))
                line_col = (
                    min(255, int(BG_COLOR[0] + 34 * strength)),
                    min(255, int(BG_COLOR[1] + 8 * strength)),
                    min(255, int(BG_COLOR[2] + 22 * strength)),
                )
                draw.line([(8, sy), (width - 9, sy)], fill=line_col, width=1)

        # Subtle animated ASCII hex/binary telemetry column along right edge
        for row_i in range(9):
            ry = header_h + 20 + row_i * 28
            bit_val = (row_i * 7 + f_idx) % 16
            glyph = f"{bit_val:X}" if (row_i + f_idx) % 3 != 0 else ("1" if (row_i + f_idx) % 2 == 0 else "0")
            dist_bg = abs(((ry - scan_y + body_h / 2) % body_h) - body_h / 2)
            glow_t = math.exp(-((dist_bg / 32.0) ** 2))
            col = blend_rgb(DIM_ASCII, WAVE_MID, glow_t * 0.75)
            draw.text((width - 26, ry), glyph, font=font_small, fill=col)

        # Prompt line: firdaaa7@portfolio:~$ cat profile.conf
        prompt_y = header_h + 16
        draw.text((pad_x, prompt_y), "firdaaa7@portfolio", font=font_small, fill=KEY_COLOR)
        draw.text((pad_x + w_user, prompt_y), ":~$ ", font=font_small, fill=HEADER_TEXT)
        draw.text((pad_x + w_user + w_tilde, prompt_y), "cat profile.conf", font=font_small, fill=PROMPT_COLOR)

        # Animated ASCII divider with travelling neon pink highlight
        div_y = prompt_y + 22
        div_cols = 61
        for ci in range(div_cols):
            ch_phase = (ci / div_cols - phase) % 1.0
            pulse = math.exp(-(((ch_phase - 0.5) / 0.12) ** 2))
            ch = "=" if pulse > 0.45 else "-"
            col = blend_rgb(BORDER_COLOR, KEY_COLOR, pulse * 0.90)
            draw.text((pad_x + ci * 8, div_y), ch, font=font_small, fill=col)

        # Profile fields with smooth ASCII decode shimmer
        start_y = div_y + 24
        row_step = 34
        val_x = pad_x + 108

        for r_idx, (key, val) in enumerate(PROFILE_FIELDS):
            ry = start_y + r_idx * row_step
            v_dist = abs(((ry - scan_y + body_h / 2) % body_h) - body_h / 2)
            row_glow = math.exp(-((v_dist / 28.0) ** 2))

            key_col = blend_rgb(KEY_COLOR, VAL_GLOW, row_glow * 0.60)
            draw.text((pad_x, ry), f"{key:<7}", font=font_main, fill=key_col)

            sep_col = blend_rgb(SEP_COLOR, PROMPT_COLOR, row_glow)
            draw.text((pad_x + 74, ry), "::", font=font_main, fill=sep_col)

            for c_idx, ch in enumerate(val):
                px = val_x + c_idx * cw
                if ch == " ":
                    continue

                x_norm = c_idx / max(1, len(val))
                crest = abs(((x_norm - (phase * 2.0 % 1.0) + 0.5) % 1.0) - 0.5)

                is_glitch = (row_glow > 0.52) and (crest < 0.065)
                if is_glitch:
                    glyph_idx = (int(char_seeds[r_idx, c_idx]) + f_idx * 3) % len(SCRAMBLE_CHARS)
                    out_ch = SCRAMBLE_CHARS[glyph_idx]
                    ch_col = KEY_COLOR
                else:
                    out_ch = ch
                    ch_col = blend_rgb(VAL_COLOR, VAL_GLOW, row_glow * 0.80)

                draw.text((px, ry), out_ch, font=font_main, fill=ch_col)

        # Bottom divider & live ASCII wave bar
        footer_line_y = height - 48
        draw.line([(pad_x, footer_line_y), (width - pad_x, footer_line_y)], fill=BORDER_COLOR, width=1)

        footer_y = height - 34
        wave_chars = 46
        for wi in range(wave_chars):
            w_val = 0.5 + 0.5 * math.sin(2.0 * math.pi * (wi / 16.0 - phase))
            ramp_idx = int(w_val * (len(WAVE_RAMP) - 1))
            w_ch = WAVE_RAMP[ramp_idx]
            w_col = blend_rgb(WAVE_DIM, WAVE_BRIGHT, w_val)
            draw.text((pad_x + wi * 8, footer_y), w_ch, font=font_small, fill=w_col)

        cursor_on = (f_idx % (frames // 2)) < (frames // 4)
        status_label = "[ASCII::LIVE]" + (" █" if cursor_on else "  ")
        draw.text((width - 134, footer_y), status_label, font=font_small, fill=KEY_COLOR)

        glow = canvas.filter(ImageFilter.GaussianBlur(radius=1.0))
        arr = np.asarray(canvas, dtype=np.float32)
        glow_arr = np.asarray(glow, dtype=np.float32)
        blended = np.clip((arr + 0.24 * glow_arr) * crt_mask, 0, 255).astype(np.uint8)
        frame_img = Image.fromarray(blended, mode="RGB")

        d2 = ImageDraw.Draw(frame_img)
        d2.rounded_rectangle([(1, 1), (width - 2, height - 2)], radius=10, outline=BORDER_COLOR, width=2)
        d2.line([(2, header_h), (width - 3, header_h)], fill=BORDER_COLOR, width=1)
        dot_y = header_h // 2
        for idx, color in enumerate([(255, 46, 147), (255, 133, 192), (92, 42, 74)]):
            cx = pad_x + idx * 14
            d2.ellipse([(cx - 3, dot_y - 3), (cx + 3, dot_y + 3)], fill=color)
        header_label = "firdaaa7@portfolio:~/profile.conf" + (" _" if cursor_on else "  ")
        d2.text((pad_x + 48, dot_y - 6), header_label, font=font_header, fill=HEADER_TEXT)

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
    print(f"Saved animated profile card (pink) -> {output_path} ({width}x{height}px, {frames} frames, {size_kb:.1f} KB)")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Pink & Black animated ASCII profile.conf GIF.")
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("assets/profile-terminal.gif"),
        help="Output GIF path (default: assets/profile-terminal.gif).",
    )
    parser.add_argument("--frames", type=int, default=36, help="Total frames (default: 36).")
    parser.add_argument("--duration", type=int, default=75, help="Frame delay in ms (default: 75).")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    render_profile_card_gif(output_path=args.output, frames=args.frames, duration_ms=args.duration)
