"""Export a contact sheet of the 32 key frames in the offline demo."""
from argparse import ArgumentParser
from pathlib import Path
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from cab import PAGES, build
from demo import Demo
from i18n import LANGUAGES, set_language, tr
from keyart import render
from profiles import CATALOG


def preview(profile, page, language):
    set_language(language)
    demo = Demo(profile)
    if page == 'menu':
        demo.press(25, ('set', 'Throttle', 8/11))
        for _ in range(230):
            demo.tick(.1)
            if demo.snapshot['speed'] * 3.6 >= 56:
                break
    frames = build(page, profile, demo.snapshot)
    if len(frames) != 32:
        raise ValueError('Expected an XL layout')
    sheet = Image.new('RGB', (8*104+16, 4*104+16), '#060F1B')
    for index, key in enumerate(frames):
        label, icon, tone, detail, *flags = key.artwork(False)
        if page != 'lang' or not key.action or key.action[0] != 'language':
            label, detail = tr(label), tr(detail)
        frame = render(label, icon, tone, detail, *flags)
        sheet.paste(frame, (12+104*(index % 8), 12+104*(index // 8)))
    return sheet


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--language', choices=LANGUAGES, default='en')
    parser.add_argument('--train', choices=[p['name'] for p in CATALOG], default=CATALOG[0]['name'])
    parser.add_argument('--page', choices=sorted(set(PAGES) - {'fleet'}), default='menu')
    parser.add_argument('--out', type=Path, default=ROOT/'docs'/'assets'/'deck-en.png')
    args = parser.parse_args()
    train = next(p for p in CATALOG if p['name'] == args.train)
    preview(train, args.page, args.language).save(args.out, 'PNG')
