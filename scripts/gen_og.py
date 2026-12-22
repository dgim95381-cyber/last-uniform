#!/usr/bin/env python3
"""페이지별 공유 그림(og:image, 1200×630 PNG)을 만든다.

종이(#f7f2e7)·잉크(#1b1a17)·주홍 도장(#b3261e) 한 가지 판형. 글꼴은 시스템의 Noto Serif/Sans CJK KR.
용량을 줄이려 48색 팔레트로 저장한다.
"""
from __future__ import annotations

import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
PAPER = (247, 242, 231)
INK = (27, 26, 23)
MUTED = (111, 104, 88)
STAMP = (179, 38, 30)
RULE = (201, 191, 169)

FONT_DIR = Path("/usr/share/fonts/pickle-hwp")
SERIF = str(FONT_DIR / "NotoSerifCJKkr-Regular.ttf")
SANS = str(FONT_DIR / "NotoSansCJKkr-Regular.ttf")
MONO = str(FONT_DIR / "NotoSansMonoCJKkr-Regular.ttf")

_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(path: str, size: int):
    key = (path, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    """한글은 공백·글자 단위로 줄바꿈."""
    lines: list[str] = []
    for para in str(text).split("\n"):
        cur = ""
        for ch in para:
            if draw.textlength(cur + ch, font=fnt) <= max_w:
                cur += ch
            else:
                if cur:
                    lines.append(cur)
                cur = ch
        lines.append(cur)
    return lines


def render(token: str, kicker: str, title: str, sub: str, stamp: str, out_dir: Path) -> Path:
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    # 테두리 이중선
    d.rectangle([26, 26, W - 27, H - 27], outline=INK, width=3)
    d.rectangle([36, 36, W - 37, H - 37], outline=RULE, width=1)

    f_k = font(MONO, 22)
    d.text((70, 66), kicker[:60], font=f_k, fill=MUTED)

    # 제목: 1~2줄
    size = 78
    while size > 44:
        f_t = font(SERIF, size)
        lines = wrap(d, title, f_t, W - 230)
        if len(lines) <= 2 and all(d.textlength(l, font=f_t) <= W - 230 for l in lines):
            break
        size -= 4
    y = 108
    for ln in lines[:2]:
        d.text((68, y), ln, font=f_t, fill=INK)
        y += int(size * 1.18)

    # 부제
    f_s = font(SANS, 27)
    y += 6
    sub_lines = wrap(d, sub, f_s, W - 200)
    for ln in sub_lines[:3]:
        d.text((70, y), ln, font=f_s, fill=(61, 56, 46))
        y += 38

    # 아래 선·출처
    d.line([70, H - 92, W - 70, H - 92], fill=INK, width=2)
    f_f = font(MONO, 20)
    d.text((70, H - 74), "출처: GenRank.com  ·  AI가 추천한 순위가 아니라 답변에 이름이 나온 횟수", font=f_f, fill=INK)
    d.text((70, H - 48), "교복 마지막 날 — 졸업식 준비표", font=font(SANS, 18), fill=MUTED)

    # 도장(비스듬히)
    stamp_layer = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp_layer)
    sd.rectangle([8, 8, 141, 141], outline=STAMP + (255,), width=6)
    sd.rectangle([18, 18, 131, 131], outline=STAMP + (255,), width=2)
    s_txt = (stamp or "졸업")[:2]
    f_st = font(SERIF, 44 if len(s_txt) == 1 else 40)
    if len(s_txt) == 1:
        sd.text((75, 75), s_txt, font=f_st, fill=STAMP + (255,), anchor="mm")
    else:
        sd.text((75, 48), s_txt[0], font=f_st, fill=STAMP + (255,), anchor="mm")
        sd.text((75, 102), s_txt[1], font=f_st, fill=STAMP + (255,), anchor="mm")
    rot = stamp_layer.rotate(-8, resample=Image.BICUBIC, expand=False)
    img.paste(rot, (W - 190, 52), rot)

    out = out_dir / f"{token}.png"
    q = img.quantize(colors=48, method=Image.Quantize.MEDIANCUT)
    q.save(out, optimize=True)
    return out


def safe_token(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "-", s).strip("-")
    return s[:60] if s else "x"


if __name__ == "__main__":
    import sys
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "../site/og")
    out.mkdir(parents=True, exist_ok=True)
    p = render("test", "SAMPLE · 마포", "마포 졸업식 준비표", "AI 6곳이 이번 주 답변에 이름을 올린 마포의 곳으로 날짜에 맞춰 준비합니다.", "졸업", out)
    print(p, p.stat().st_size, "bytes")
