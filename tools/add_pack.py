"""
Adds (or replaces) one pack of ready 512x512 WebP stickers in the stickers repo and its catalog.json.

  python add_pack.py <repo> <stickers dir> <pack id> <name> <publisher> <position> <emoji list, | separated>
"""
import json
import os
import shutil
import sys

from PIL import Image

repo, src, pack_id, name, publisher, position, emojis = sys.argv[1:8]
emojis = emojis.split('|')
files = sorted(f for f in os.listdir(src) if f.endswith('.webp'))
assert 3 <= len(files) <= 30, len(files)
assert len(emojis) == len(files), (len(emojis), len(files))
dest = os.path.join(repo, 'packs', pack_id)
shutil.rmtree(dest, ignore_errors=True)
os.makedirs(dest)
stickers = []
for i, f in enumerate(files, 1):
    data = open(os.path.join(src, f), 'rb').read()
    assert len(data) <= 100 * 1024
    out = f'{i:02d}.webp'
    open(os.path.join(dest, out), 'wb').write(data)
    stickers.append({'image': f'packs/{pack_id}/{out}', 'emojis': [e for e in emojis[i - 1].split(',') if e][:3]})
tray = Image.open(os.path.join(src, files[0])).convert('RGBA').resize((96, 96), Image.LANCZOS)
tray.save(os.path.join(dest, 'tray.png'), optimize=True)
assert os.path.getsize(os.path.join(dest, 'tray.png')) <= 50 * 1024

path = os.path.join(repo, 'catalog.json')
catalog = json.load(open(path, encoding='utf-8'))
catalog['packs'] = [p for p in catalog['packs'] if p['id'] != pack_id]
catalog['packs'].insert(int(position), {'id': pack_id, 'name': name, 'publisher': publisher, 'animated': False,
                                        'tray': f'packs/{pack_id}/tray.png', 'stickers': stickers})
with open(path, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(catalog, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(pack_id, len(stickers), 'stickers; catalog now has', len(catalog['packs']), 'packs')
