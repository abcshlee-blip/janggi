#!/usr/bin/env python3
"""명인 장기 PWA 아이콘 생성
   - 다크 우드(#1c1510) 바탕 + 금색 테두리 장기판 + 금색 將 장기알
   - icon-192 / icon-512 / icon-maskable-512 / apple-touch-icon / 확인용 프리뷰 생성
   실행: python3 make_icons.py
"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

SS = 2                                  # 슈퍼샘플 배율
SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf"
SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", size)


def background(S):
    """다크 우드 바탕: 따뜻한 중심광 + 세로 나뭇결 + 비네트"""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    nx, ny = xx / S, yy / S

    edge = np.array([23, 17, 12], np.float32)     # #17110c
    mid = np.array([58, 42, 29], np.float32)      # #3a2a1d
    t = np.clip(ny * 0.55 + 0.1, 0, 1)[:, :, None]
    bg = mid * (1 - t) + edge * t

    d = np.sqrt((nx - 0.5) ** 2 + (ny - 0.42) ** 2) / 0.72
    glow = np.clip(1 - d, 0, 1) ** 2 * 0.55
    bg = bg * (1 - glow[..., None]) + np.array([92, 66, 40], np.float32) * glow[..., None]

    grain = np.sin(nx * 46 + np.sin(ny * 4.2) * 1.4 + np.sin(ny * 11) * 0.5)
    grain = np.clip((grain * 0.5 + 0.5) ** 3 - 0.30, 0, 1)
    bg = bg + (np.array([255, 224, 176], np.float32) - bg) * grain[..., None] * 0.055

    dd = np.sqrt((nx - 0.5) ** 2 + (ny - 0.5) ** 2) / 0.76
    vig = np.clip(dd, 0, 1) ** 1.6
    bg = bg * (1 - 0.62 * vig[..., None])

    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def board_frame(img, S):
    """장기판 테두리 느낌의 둥근 금색 프레임"""
    frame = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(frame)
    inset = S * 0.058
    d.rounded_rectangle(
        [inset, inset, S - inset, S - inset],
        radius=S * 0.155,
        outline=(212, 164, 76, 135),
        width=max(2, int(S * 0.0075)),
    )
    inset2 = S * 0.082
    d.rounded_rectangle(
        [inset2, inset2, S - inset2, S - inset2],
        radius=S * 0.135,
        outline=(212, 164, 76, 46),
        width=max(1, int(S * 0.0028)),
    )
    # 프레임 안쪽 판면을 살짝 밝게
    plate = Image.new("L", (S, S), 0)
    ImageDraw.Draw(plate).rounded_rectangle(
        [inset, inset, S - inset, S - inset], radius=S * 0.155, fill=110
    )
    plate = plate.filter(ImageFilter.GaussianBlur(S * 0.012))
    warm = Image.new("RGBA", (S, S), (104, 75, 44, 255))
    img = Image.composite(warm, img, plate.point(lambda v: int(v * 0.40)))
    return Image.alpha_composite(img, frame)


def fitted_glyph_mask(S, cx, cy, max_extent, glyph="將", font_path=SERIF):
    """글자를 정사각 박스(max_extent) 안에 꼭 맞게 그린 마스크"""
    size = int(max_extent)
    for _ in range(40):
        font = _font(font_path, size)
        box = font.getbbox(glyph)
        w, h = box[2] - box[0], box[3] - box[1]
        if w <= 0 or h <= 0:
            break
        if max(w, h) >= max_extent and size > 8:
            size -= 1
        else:
            break
    font = _font(font_path, size)
    box = font.getbbox(glyph)
    w, h = box[2] - box[0], box[3] - box[1]
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).text(
        (cx - w / 2 - box[0], cy - h / 2 - box[1]), glyph, font=font, fill=255
    )
    return mask


def disc(img, S, radius, center_y=0.475):
    """금테 두른 나무 장기알 + 가운데 將"""
    cx, cy = S / 2, S * center_y
    r = S * radius

    # 바닥 그림자
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse(
        [cx - r * 1.04, cy - r * 0.94, cx + r * 1.04, cy + r * 1.12], fill=(0, 0, 0, 170)
    )
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(S * 0.022)))

    # 알몸통: 위쪽 밝고 아래쪽 어두운 나무 그라데이션
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(body).ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255))
    yy = np.clip((np.arange(S) - (cy - r)) / (2 * r), 0, 1)[:, None, None]
    top = np.array([86, 60, 39], np.float32)
    bot = np.array([41, 29, 20], np.float32)
    band = top[None, None, :] * (1 - yy) + bot[None, None, :] * yy
    grad = Image.fromarray(np.clip(np.repeat(band, S, axis=1), 0, 255).astype(np.uint8),
                           "RGB").convert("RGBA")
    grad.putalpha(body.split()[3])
    img = Image.alpha_composite(img, grad)

    # 금테
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ring)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(228, 182, 98, 255),
               width=max(2, int(S * 0.0155)))
    dr.ellipse([cx - r * 0.905, cy - r * 0.905, cx + r * 0.905, cy + r * 0.905],
               outline=(212, 164, 76, 60), width=max(1, int(S * 0.004)))
    img = Image.alpha_composite(img, ring.filter(ImageFilter.GaussianBlur(S * 0.012)))
    img = Image.alpha_composite(img, ring)

    # 將 — 금색 세로 그라데이션 + 은은한 발광 (알 지름의 62% 안에 맞춤)
    mask = fitted_glyph_mask(S, cx, cy - S * 0.002, r * 1.06)

    halo = mask.filter(ImageFilter.GaussianBlur(S * 0.014)).point(lambda v: int(v * 0.5))
    img = Image.alpha_composite(
        img,
        Image.composite(Image.new("RGBA", (S, S), (255, 204, 118, 255)),
                        Image.new("RGBA", (S, S), (0, 0, 0, 0)), halo),
    )

    gy = np.linspace(0, 1, S)[:, None, None]
    t0 = np.array([255, 238, 199], np.float32)
    t1 = np.array([212, 156, 72], np.float32)
    tarr = np.repeat(t0[None, None, :] * (1 - gy) + t1[None, None, :] * gy, S, axis=1)
    timg = Image.fromarray(np.clip(tarr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return Image.alpha_composite(
        img, Image.composite(timg, Image.new("RGBA", (S, S), (0, 0, 0, 0)), mask)
    )


def build(S, maskable=False):
    img = background(S)
    if maskable:
        # 마스커블: 안전영역(지름 80%) 안에 알을 넣고 배경은 가장자리까지 채움
        return disc(img, S, 0.250, center_y=0.5)
    img = board_frame(img, S)
    return disc(img, S, 0.288)


def main():
    M = 1024 * SS // 2                  # 1024 기준으로 그린 뒤 축소
    master = build(M)
    maskable = build(M, maskable=True)

    def save(src, size, name):
        out = src.resize((size, size), Image.LANCZOS).convert("RGB")
        out.save(name, optimize=True)
        return out

    save(master, 512, "icon-512.png")
    save(master, 192, "icon-192.png")
    save(maskable, 512, "icon-maskable-512.png")
    save(master, 180, "apple-touch-icon.png")

    # ---------- 확인용 프리뷰 ----------
    W, H = 1200, 880
    preview = Image.new("RGB", (W, H), (18, 13, 10))
    d = ImageDraw.Draw(preview)
    d.text((40, 26), "명인 장기 PWA 아이콘 프리뷰", font=_font(SANS, 26), fill=(243, 234, 220))

    big = master.resize((420, 420), Image.LANCZOS).convert("RGB")
    mk = maskable.resize((420, 420), Image.LANCZOS).convert("RGB")
    preview.paste(big, (40, 82))
    preview.paste(mk, (500, 82))

    # 마스커블 원형 크롭 확인
    mask = Image.new("L", (420, 420), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 419, 419], fill=255)
    circ = Image.new("RGB", (420, 420), (18, 13, 10))
    circ.paste(mk, (0, 0), mask)
    preview.paste(circ, (500, 82))

    # 실제 크기(192 / 180 / 76)
    lab = _font(SANS, 17)
    d.text((40, 520), "icon-512 (420px로 확대 표시)", font=lab, fill=(184, 163, 137))
    d.text((500, 520), "icon-maskable-512 · 원형 마스크 안전영역", font=lab, fill=(184, 163, 137))

    d.text((40, 566), "실제 크기", font=lab, fill=(243, 234, 220))
    x = 40
    for size, name in [(192, "192"), (180, "180"), (76, "76")]:
        icon = master.resize((size, size), Image.LANCZOS).convert("RGB")
        y = 596 + (192 - size) // 2
        preview.paste(icon, (x, y))
        d.text((x, 596 + 200), name + "px", font=lab, fill=(184, 163, 137))
        x += size + 70

    preview.save("icon-preview.png", optimize=True)
    print("icons written: icon-192, icon-512, icon-maskable-512, apple-touch-icon, icon-preview")


if __name__ == "__main__":
    main()
