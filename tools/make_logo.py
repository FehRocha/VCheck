"""Gera os arquivos de logo do VChek (favicon, ícone e SVG) na pasta assets/.

Uso:  python tools/make_logo.py
"""
import os
from PIL import Image, ImageDraw

BG = "#0D1C28"
TEAL = "#2BB3B1"
GOLD = "#E8B84A"
S = 1024  # tamanho de desenho (depois reduzido, para suavizar as bordas)

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")

CHECK = [(268, 548), (430, 708), (752, 338)]
CHECK_W = 112
DOT = (846, 206, 62)


def _line(draw, pts, width, color):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
    r = width // 2
    for x, y in pts:
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)


def draw_logo(rounded=True):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if rounded:
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=230, fill=BG)
    else:
        d.rectangle([0, 0, S, S], fill=BG)
    _line(d, CHECK, CHECK_W, TEAL)
    x, y, r = DOT
    d.ellipse([x - r, y - r, x + r, y + r], fill=GOLD)
    return img


def main():
    os.makedirs(ASSETS, exist_ok=True)
    big = draw_logo(rounded=True)
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(ASSETS, "logo.png"))
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(ASSETS, "favicon.png"))
    # ícone para a tela inicial do iPhone (sem cantos transparentes)
    draw_logo(rounded=False).resize((180, 180), Image.LANCZOS).save(
        os.path.join(ASSETS, "apple-touch-icon.png"))
    big.resize((64, 64), Image.LANCZOS).save(
        os.path.join(ASSETS, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="256" height="256">
  <rect width="{S}" height="{S}" rx="230" fill="{BG}"/>
  <polyline points="{' '.join(f'{x},{y}' for x, y in CHECK)}" fill="none" stroke="{TEAL}" stroke-width="{CHECK_W}" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="{DOT[0]}" cy="{DOT[1]}" r="{DOT[2]}" fill="{GOLD}"/>
</svg>
"""
    with open(os.path.join(ASSETS, "logo.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    print("logo gerado em", ASSETS)


if __name__ == "__main__":
    main()
