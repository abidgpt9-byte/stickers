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
- `tools/build_packs.py` rebuilds the 10 OpenMoji packs from the OpenMoji release.

Then commit and push; GitHub Pages publishes the new catalog within a few minutes.

## catalog.json format

```json
{
  "version": 1,
  "packs": [
    {
      "id": "happy-faces",
      "name": "Happy Faces",
      "publisher": "OpenMoji (CC BY-SA 4.0)",
      "animated": false,
      "tray": "packs/happy-faces/tray.png",
      "stickers": [
        { "image": "packs/happy-faces/01.webp", "emojis": ["😀"], "name": "grinning face" }
      ]
    }
  ]
}
```

Paths are relative to the catalog's own URL. A pack holds 3–30 stickers, as WhatsApp requires;
`emojis` gives WhatsApp up to three emoji for each sticker.

## Licence and attribution

**Romantic Couple** (`packs/romantic-couple/`): original artwork made for the Sticker Maker app by its developer with an AI image generator, cut from the sheet and given a white sticker outline. Not covered by the OpenMoji licence below; all rights reserved by the developer.

**All other packs:** the artwork is from [OpenMoji](https://openmoji.org) 17.0.0 — the open-source emoji and
icon project — licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
The images were cropped, resized to 512×512, given a white sticker outline and converted to WebP.
These adapted stickers are shared under the same licence, CC BY-SA 4.0.
