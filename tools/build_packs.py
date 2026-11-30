"""
Builds 10 WhatsApp-ready sticker packs from OpenMoji 17.0.0 (CC BY-SA 4.0) into the stickers repo.

  python -I build_packs.py <openmoji.json> <618x618 png dir> <repo dir>

Each sticker: 512x512 WebP with transparent background, white sticker outline, <= 100 KB.
Each pack: 96x96 PNG tray icon (<= 50 KB). catalog.json lists packs with relative paths.
"""
import io
import json
import os
import sys

from PIL import Image, ImageFilter

OPENMOJI_JSON, PNG_DIR, REPO = sys.argv[1:4]

PER_PACK = 30
SIZE = 512
MARGIN = 20          # transparent space around the outline
OUTLINE = 14         # white sticker border width, in output pixels
MAX_STICKER = 100 * 1024
MAX_TRAY = 50 * 1024

# Left out on purpose: rude gestures, and repetitive moon phases.
EXCLUDE = {'1F595'} | {f'1F31{d}' for d in '12345678'}

# Hand-picked emoji placed at the start of a pack, before its subgroups fill the rest.
FIRST = {
    'love-hearts': ['1F48B', '1F48F', '1F491', '1F339', '1F490', '1F496', '1F497', '1F498'],
}
# Subgroup items that do not fit a pack's theme.
SKIP = {
    'love-hearts': {'1F4A2', '1F4A5', '1F4AB', '1F4A6', '1F4A8', '1F573', '1F4AC', '1F5E8', '1F5EF', '1F4AD', '1F4A4'},
}

PACKS = [
    ('happy-faces', 'Happy Faces', ['face-smiling', 'face-affection', 'face-tongue', 'face-hand', 'face-glasses', 'face-hat']),
    ('moods', 'Moods & Feelings', ['face-neutral-skeptical', 'face-sleepy', 'face-concerned', 'face-unwell', 'face-negative', 'face-costume']),
    ('love-hearts', 'Love & Hearts', ['heart', 'emotion', 'face-affection']),
    ('hand-gestures', 'Hand Gestures', ['hand-fingers-open', 'hand-fingers-partial', 'hand-single-finger', 'hand-fingers-closed', 'hands', 'hand-prop']),
    ('cute-animals', 'Cute Animals', ['cat-face', 'monkey-face', 'animal-mammal']),
    ('birds-sea', 'Birds, Bugs & Sea', ['animal-bird', 'animal-marine', 'animal-bug', 'animal-reptile']),
    ('yummy-food', 'Yummy Food', ['food-fruit', 'food-sweet', 'food-prepared', 'drink']),
    ('party', 'Party & Celebration', ['event', 'award-medal', 'arts-crafts']),
    ('sports-games', 'Sports & Games', ['sport', 'game']),
    ('weather-nature', 'Weather & Nature', ['sky-weather', 'plant-flower', 'plant-other']),
]

PUBLISHER = 'OpenMoji (CC BY-SA 4.0)'


def load_entries():
    data = json.load(open(OPENMOJI_JSON, encoding='utf-8'))
    standard = [e for e in data
                if not e.get('skintone')
                and not e['group'].startswith('extras')
                and e['group'] not in ('flags', 'component')
                and e['hexcode'] not in EXCLUDE]
    standard.sort(key=lambda e: int(e.get('order') or 0) if str(e.get('order') or '').isdigit() else 10 ** 9)
    return standard


def stickerize(src):
    """Crop to content, fit inside the canvas, and add a white outline like WhatsApp stickers."""
    img = Image.open(src).convert('RGBA')
    img = img.crop(img.getchannel('A').getbbox())
    room = SIZE - 2 * (MARGIN + OUTLINE)
    scale = room / max(img.size)
    img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)
    canvas = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(img, ((SIZE - img.width) // 2, (SIZE - img.height) // 2), img)
    alpha = canvas.getchannel('A').point(lambda a: 255 if a > 24 else 0)
    grown = alpha
    for _ in range(OUTLINE // 2):          # MaxFilter(5) grows by 2 px per pass
        grown = grown.filter(ImageFilter.MaxFilter(5))
    grown = grown.filter(ImageFilter.GaussianBlur(1))
    border = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 0))
    border.putalpha(grown)
    return Image.alpha_composite(border, canvas)


def webp_bytes(img):
    buf = io.BytesIO()
    img.save(buf, 'WEBP', lossless=True, method=6)
    if buf.tell() <= MAX_STICKER:
        return buf.getvalue()
    for q in (92, 85, 75, 65):
        buf = io.BytesIO()
        img.save(buf, 'WEBP', quality=q, method=6, alpha_quality=100)
        if buf.tell() <= MAX_STICKER:
            return buf.getvalue()
    raise SystemExit('sticker too large even at low quality')


def main():
    entries = load_entries()
    used = set()
    catalog = {'version': 1, 'license': 'CC BY-SA 4.0',
               'attribution': 'Emoji artwork by OpenMoji (openmoji.org), licensed CC BY-SA 4.0. '
                              'Resized and given a white sticker outline.',
               'packs': []}
    for pack_id, name, subgroups in PACKS:
        chosen = []
        by_hex = {e['hexcode']: e for e in entries}
        for hx in FIRST.get(pack_id, []):
            e = by_hex.get(hx)
            if e and hx not in used and os.path.exists(os.path.join(PNG_DIR, hx + '.png')):
                chosen.append(e)
                used.add(hx)
        for hx in SKIP.get(pack_id, ()):
            used.add(hx)
        for sg in subgroups:
            for e in entries:
                if e['subgroups'] == sg and e['hexcode'] not in used and len(chosen) < PER_PACK:
                    path = os.path.join(PNG_DIR, e['hexcode'] + '.png')
                    if os.path.exists(path):
                        chosen.append(e)
                        used.add(e['hexcode'])
        if len(chosen) < 3:
            raise SystemExit(f'{pack_id}: only {len(chosen)} emoji')
        out_dir = os.path.join(REPO, 'packs', pack_id)
        os.makedirs(out_dir, exist_ok=True)
        stickers = []
        for i, e in enumerate(chosen, 1):
            img = stickerize(os.path.join(PNG_DIR, e['hexcode'] + '.png'))
            fname = f'{i:02d}.webp'
            with open(os.path.join(out_dir, fname), 'wb') as f:
                f.write(webp_bytes(img))
            stickers.append({'image': f'packs/{pack_id}/{fname}', 'emojis': [e['emoji']], 'name': e['annotation']})
            if i == 1:
                tray = img.resize((96, 96), Image.LANCZOS)
                tray.save(os.path.join(out_dir, 'tray.png'), optimize=True)
                assert os.path.getsize(os.path.join(out_dir, 'tray.png')) <= MAX_TRAY
        catalog['packs'].append({'id': pack_id, 'name': name, 'publisher': PUBLISHER, 'animated': False,
                                 'tray': f'packs/{pack_id}/tray.png', 'stickers': stickers})
        print(f'{pack_id}: {len(stickers)} stickers')
    with open(os.path.join(REPO, 'catalog.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
