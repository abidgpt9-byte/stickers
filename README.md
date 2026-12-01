# Sticker packs

Sticker packs served to the Sticker Maker app through GitHub Pages.

- Catalog: `catalog.json` (the app reads this first)
- Packs: `packs/<pack-id>/` with `tray.png` (96×96) and `01.webp` … `30.webp` (512×512, under 100 KB each)

## Making packs

Needs Python 3 with Pillow (`pip install Pillow`).

- Cut an AI sticker sheet (white background, even grid) into stickers:
  `python tools/cut_sheet.py sheet.png out/ 4x4`
- Add those stickers as a pack (position 0 = first in the app):
  `python tools/add_pack.py . out/ my-pack "My Pack" "Sticker Maker" 0 "🤗|😘|..."` (one emoji group per sticker, `,` between emoji)
- `tools/build_packs.py` can rebuild emoji packs from the OpenMoji release (CC BY-SA 4.0); those packs were removed on 2026-12-01 and are not published.

Then commit and push; GitHub Pages publishes the new catalog within a few minutes.

## catalog.json format

```json
{
  "version": 1,
  "packs": [
    {
      "id": "romantic-couple",
      "name": "Romantic Couple",
      "publisher": "Sticker Maker",
      "animated": false,
      "tray": "packs/romantic-couple/tray.png",
      "stickers": [
        { "image": "packs/romantic-couple/01.webp", "emojis": ["🥰"], "name": "hug" }
      ]
    }
  ]
}
```

Paths are relative to the catalog's own URL. A pack holds 3–30 stickers, as WhatsApp requires;
`emojis` gives WhatsApp up to three emoji for each sticker.

## Licence and attribution

**Romantic Couple** (`packs/romantic-couple/`), **Romantic Couple 2** (`packs/romantic-couple-2/`), **Romantic Couple 3** (`packs/romantic-couple-3/`), **Sweet Girl** (`packs/sweet-girl/`), **Love Words** (`packs/love-words/`), **Moody Girl** (`packs/moody-girl/`) and **Couple Fights** (`packs/couple-fights/`): original artwork made for the Sticker Maker app by its developer with an AI image generator, cut from the sheet and given a white sticker outline. All rights reserved by the developer.

The OpenMoji emoji packs (CC BY-SA 4.0) that were published here earlier were removed on 2026-12-01.
