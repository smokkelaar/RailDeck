"""Render 32 real key frames from the offline demo or a reproducible example."""
from argparse import ArgumentParser
from pathlib import Path
import sys
import time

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
    return sheet_for(build(page, profile, demo.snapshot),page)


def coupled_example(language):
    """Recreate the final open door on 1A84, without a TSW connection."""
    from train_catalog import snapshot
    set_language(language)
    train=next(p for p in CATALOG if p['short']=='802 ×5')
    d=snapshot(train, 'RVM_RIV_GWR_Class802_09_L_DPTF_5Car_C','')
    d.update(CombinedHandle=-.9, DoorInterlock=False, Reverser=.6666)
    d['_door_scan']=dict(identity=d['_id'],indices=tuple(range(10)),counts=(0,)*9+(1,),
                          drivable=0,timestamp=time.monotonic(),running=False)
    return sheet_for(build('deuren', train,d),'deuren')


def sheet_for(frames,page):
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
    parser.add_argument('--coupled-example',action='store_true',help='Show car 10 on the Class 802 door page')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    train = next(p for p in CATALOG if p['name'] == args.train)
    name='doors' if args.coupled_example else 'deck'
    path=args.out or ROOT/'docs'/'assets'/f'{name}-{args.language}.png'
    sheet=coupled_example(args.language) if args.coupled_example else preview(train,args.page,args.language)
    sheet.save(path, 'PNG')
