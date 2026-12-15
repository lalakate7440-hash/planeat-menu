#!/usr/bin/env python3
"""오늘의 식단 — 앱 아이콘 생성기.

도시락(2단 + 손잡이) 심볼을 따뜻한 그라데이션 위에 그려
웹(docs/)과 안드로이드(mipmap-*) 아이콘 PNG 를 한 번에 만든다.

    python3 scripts/make_icons.py

색·비율은 docs/icon.svg, docs/icon-maskable-512.png,
android/app/src/main/res/drawable/ic_launcher_foreground.xml 과 짝을 이룬다.
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

TOP = (0xFF, 0xC4, 0x6B)      # 그라데이션 위쪽 (#FFC46B)
BOTTOM = (0xE8, 0x6F, 0x21)   # 그라데이션 아래쪽 (#E86F21)
CREAM = (0xFF, 0xF8, 0xEC)    # 도시락 색 (#FFF8EC)

MASTER = 2048  # 기준 캔버스(512 좌표계의 4배)에서 한 번만 그려 축소한다


def gradient(size: int) -> Image.Image:
    """좌상단 → 우하단 대각선 그라데이션."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    dx, dy = 0.35 * size, float(size)
    t = np.clip((x * dx + y * dy) / (dx * dx + dy * dy), 0.0, 1.0)[..., None]
    top = np.array(TOP, dtype=np.float32)
    bottom = np.array(BOTTOM, dtype=np.float32)
    rgb = top + (bottom - top) * t
    return Image.fromarray(rgb.round().astype(np.uint8), "RGB")


def rounded_mask(size: int, radius_ratio: float = 116 / 512) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size - 1, size - 1], radius=round(size * radius_ratio), fill=255
    )
    return mask


def circle_mask(size: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    return mask


def draw_symbol(img: Image.Image, canvas: int, scale: float = 1.0) -> None:
    """512 기준 좌표로 도시락을 그린다(중심 기준 scale 배).

    뚜껑 + 몸통 + 손잡이 + 뚜껑 사이로 나온 젓가락 한 쌍.
    """
    d = ImageDraw.Draw(img)
    s = canvas / 512 * scale
    c = canvas / 2

    def p(v: float) -> float:
        return (v - 256) * s + c

    # 뚜껑 사이로 삐져나온 젓가락 (먼저 그려 뚜껑에 가리게)
    for dy in (0, 16):
        d.line(
            [(p(296 + dy * 0.4), p(212 + dy)), (p(392 + dy * 0.4), p(152 + dy))],
            fill=CREAM, width=round(12 * s),
        )

    # 손잡이 아치
    d.arc(
        [p(256) - 56 * s, p(196) - 56 * s, p(256) + 56 * s, p(196) + 56 * s],
        start=180, end=360, fill=CREAM, width=round(26 * s),
    )

    # 뚜껑
    d.rounded_rectangle([p(124), p(196), p(388), p(246)], radius=round(24 * s), fill=CREAM)

    # 몸통
    d.rounded_rectangle([p(140), p(258), p(372), p(378)], radius=round(32 * s), fill=CREAM)


GLYPH = 1.15  # 512 좌표계 기준 심볼 확대 배율(아이콘 안에서 꽉 차 보이게)


def master(scale: float = 1.0, bleed: bool = False, shape: str = "rounded") -> Image.Image:
    img = gradient(MASTER).convert("RGBA")
    draw_symbol(img, MASTER, scale * GLYPH)
    if not bleed:
        img.putalpha(circle_mask(MASTER) if shape == "circle" else rounded_mask(MASTER))
    return img


def save(img: Image.Image, rel: str, size: int | None = None) -> None:
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out = img if size is None else img.resize((size, size), Image.LANCZOS)
    out.save(path, "PNG", optimize=True)
    print(f"  {rel}  {out.size[0]}x{out.size[1]}  {os.path.getsize(path)} bytes")


def main() -> int:
    rounded = master()
    circle = master(scale=0.88, shape="circle")
    maskable = master(scale=0.72, bleed=True)

    print("웹 아이콘")
    save(rounded, "docs/icon-512.png", 512)
    save(rounded, "docs/icon-192.png", 192)
    save(rounded, "docs/apple-touch-icon.png", 180)
    save(maskable, "docs/icon-maskable-512.png", 512)

    print("안드로이드 레거시 아이콘 (API 24~25)")
    for name, px in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
        save(rounded, f"android/app/src/main/res/mipmap-{name}/ic_launcher.png", px)
        save(circle, f"android/app/src/main/res/mipmap-{name}/ic_launcher_round.png", px)

    print("미리보기")
    save(rounded, "tmp-icon-preview.png", 1024)
    return 0


if __name__ == "__main__":
    sys.exit(main())
