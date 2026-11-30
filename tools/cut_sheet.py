"""
Cuts a white-background sticker sheet into separate 512x512 WhatsApp stickers.

  python cut_sheet.py <sheet image> <out dir>

1. Finds the stickers: pixels that are not near-white form the artwork; rows and columns of the sheet with no
   artwork separate the grid cells.
2. In each cell, the background and the sheet's own white border are the near-white region connected to the
   cell's edge (flood fill). Everything else is artwork; interior whites (eyes, mugs) are kept.
3. The artwork is scaled into 512x512 and given a fresh, even white outline, then saved as WebP <= 100 KB.
"""
import io
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

SIZE = 512
MARGIN = 16
OUTLINE = 14
MAX_BYTES = 100 * 1024
WHITE = 236          # a channel above this counts as "white"


def runs(flags, min_gap):
    """Index ranges where flags is True, split by gaps of at least min_gap False values."""
    out, start, gap = [], None, 0
    for i, f in enumerate(flags):
        if f:
            if start is None:
                start = i
            gap = 0
            end = i
        elif start is not None:
            gap += 1
            if gap >= min_gap:
                out.append((start, end + 1))
                start, gap = None, 0
    if start is not None:
        out.append((start, end + 1))
    return out


def ink_mask(img):
    """L mask: 255 where the pixel is not near-white."""
    r, g, b = img.convert('RGB').split()
    m = Image.merge('RGB', (r, g, b)).convert('L')
    lo = Image.eval(r, lambda v: 255 if v < WHITE else 0)
    lo2 = Image.eval(g, lambda v: 255 if v < WHITE else 0)
    lo3 = Image.eval(b, lambda v: 255 if v < WHITE else 0)
    from PIL import ImageChops
    return ImageChops.lighter(ImageChops.lighter(lo, lo2), lo3)


def cells(sheet):
    ink = ink_mask(sheet)
    w, h = ink.size
    px = ink.load()
    row_has = [any(px[x, y] for x in range(0, w, 2)) for y in range(h)]
    bands = [(a, b) for a, b in runs(row_has, 12) if b - a > 60]
    result = []
    for top, bottom in bands:
        col_has = [any(px[x, y] for y in range(top, bottom, 2)) for x in range(w)]
        for left, right in runs(col_has, 12):
            if right - left > 60:
                result.append((left, top, right, bottom))
    return result


INK = 205           # min(r,g,b) below this is artwork, not paper, border or shadow
MIN_PART = 120       # pixels; smaller isolated bits are shadow specks


def artwork(cell_img):
    """
    RGBA of the cell's artwork only. Ink = clearly coloured or dark pixels; small specks are dropped, gaps
    of a few pixels are bridged, and every hole not reachable from the cell edge is filled, so interior
    whites (eyes, mugs, speech bubbles) stay while the paper, the old white border and its grey rim go.
    """
    pad = 8
    canvas = Image.new('RGB', (cell_img.width + 2 * pad, cell_img.height + 2 * pad), (255, 255, 255))
    canvas.paste(cell_img, (pad, pad))
    w, h = canvas.size
    src = canvas.load()
    ink = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r, g, b = src[x, y]
            if min(r, g, b) < INK or (max(r, g, b) - min(r, g, b)) > 45:
                ink[y][x] = 1
    # Drop small isolated components (shadow specks, JPEG noise).
    seen = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if ink[y][x] and not seen[y][x]:
                comp, stack = [], [(x, y)]
                seen[y][x] = True
                while stack:
                    cx, cy = stack.pop()
                    comp.append((cx, cy))
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < w and 0 <= ny < h and ink[ny][nx] and not seen[ny][nx]:
                            seen[ny][nx] = True
                            stack.append((nx, ny))
                if len(comp) < MIN_PART:
                    for cx, cy in comp:
                        ink[cy][cx] = 0
    mask = Image.new('L', (w, h), 0)
    mp = mask.load()
    for y in range(h):
        for x in range(w):
            if ink[y][x]:
                mp[x, y] = 255
    # Bridge small gaps in the line art, then fill every hole not connected to the outside.
    closed = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    outside = closed.copy()
    ImageDraw.floodfill(outside, (0, 0), 128)
    filled = outside.point(lambda v: 0 if v == 128 else 255)
    filled = filled.filter(ImageFilter.GaussianBlur(0.6))
    rgba = canvas.convert('RGBA')
    rgba.putalpha(filled)
    return rgba.crop(filled.point(lambda a: 255 if a > 20 else 0).getbbox())


def stickerize(art):
    room = SIZE - 2 * (MARGIN + OUTLINE)
    scale = room / max(art.size)
    art = art.resize((round(art.width * scale), round(art.height * scale)), Image.LANCZOS)
    canvas = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    canvas.alpha_composite(art, ((SIZE - art.width) // 2, (SIZE - art.height) // 2))
    alpha = canvas.getchannel('A').point(lambda a: 255 if a > 40 else 0)
    grown = alpha
    for _ in range(OUTLINE // 2):
        grown = grown.filter(ImageFilter.MaxFilter(5))
    grown = grown.filter(ImageFilter.GaussianBlur(1))
    border = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 0))
    border.putalpha(grown)
    return Image.alpha_composite(border, canvas)


def webp(img):
    for kwargs in ({'lossless': True, 'method': 6}, {'quality': 92, 'method': 6}, {'quality': 85, 'method': 6},
                   {'quality': 75, 'method': 6}, {'quality': 65, 'method': 6}):
        buf = io.BytesIO()
        img.save(buf, 'WEBP', **kwargs)
        if buf.tell() <= MAX_BYTES:
            return buf.getvalue(), kwargs
    raise SystemExit('too large')


def main():
    sheet = Image.open(sys.argv[1]).convert('RGB')
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 3:  # explicit grid "COLSxROWS": equal cells
        cols, rows = map(int, sys.argv[3].split('x'))
        cw, ch = sheet.width / cols, sheet.height / rows
        boxes = [(round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch))
                 for r in range(rows) for c in range(cols)]
    else:
        boxes = cells(sheet)
    print(len(boxes), 'stickers found')
    for i, box in enumerate(boxes, 1):
        art = artwork(sheet.crop(box))
        img = stickerize(art)
        data, how = webp(img)
        path = os.path.join(out, f'{i:02d}.webp')
        open(path, 'wb').write(data)
        print(f'{i:02d}', box, f'{len(data) // 1024} KB', how)


if __name__ == '__main__':
    main()
