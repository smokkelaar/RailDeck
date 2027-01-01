"""LCD keys for the 8 × 4 Stream Deck XL, in normal viewing orientation."""

from functools import lru_cache
from math import cos, radians, sin
import re
from unicodedata import normalize

from PIL import Image, ImageDraw, ImageFont

try:
    if __package__:
        from .i18n import get_language
    else:
        from i18n import get_language
except ImportError:
    # Also allow a standalone preview before the translation module is loaded.
    def get_language():
        return 'nl'


# Tinted enamel and signal colours. Inverting a lit key keeps text legible.
_COLORS = {
    'blue':   ('#082753', '#73BBFF'),
    'yellow': ('#092B60', '#FFCE22'),
    'green':  ('#053A35', '#60F5B4'),
    'red':    ('#760F23', '#FF938A'),
    'orange': ('#512809', '#FFAE4B'),
    'cyan':   ('#003849', '#5EE4FF'),
    'purple': ('#33215A', '#D6B2FF'),
    'gray':   ('#253445', '#CFDDE8'),
}
_S = 4
_DARK = '#061934'
_WHITE = '#FAFCFF'
_CJK = re.compile(r'[\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff01-\uffef]')
_KANA = re.compile(r'[\u3041-\u3096\u30a1-\u30fa\uff66-\uff9f]')
_UI_FONTS = {
    'zh': ('msyhbd.ttc', 'msyh.ttc', 'simsun.ttc', 'NotoSansCJKsc-Bold.otf'),
    'ja': ('YuGothB.ttc', 'YuGothM.ttc', 'msgothic.ttc', 'NotoSansCJKjp-Bold.otf',
           'msyhbd.ttc'),
}


def _script(text):
    """Language choices display their own names regardless of the active locale."""
    if not text:
        language = get_language()
        return language if language in _UI_FONTS else ''
    if not _CJK.search(text):
        return ''
    if '简体中文' in text:
        return 'zh'
    if '日本語' in text or _KANA.search(text):
        return 'ja'
    return 'ja' if get_language() == 'ja' else 'zh'


def ui_family(text='', default='Segoe UI'):
    """Choose a Tk family for a caption or, without text, the current language."""
    return {'zh': 'Microsoft YaHei UI', 'ja': 'Yu Gothic UI'}.get(_script(text), default)


@lru_cache(maxsize=64)
def _ui_font(script, size, default):
    for path in (*_UI_FONTS.get(script, ()), default, 'arialbd.ttf', 'DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def ui_font(text, size, default='segoeuib.ttf'):
    """Pillow font at the caller's pixel size, including any supersampling."""
    return _ui_font(_script(text), size, default)


@lru_cache(maxsize=84)
def _font(size, width):
    try:
        font = ImageFont.truetype('bahnschrift.ttf', size * _S)
        font.set_variation_by_axes([700, width])
        return font
    except (OSError, ValueError, AttributeError):
        for name in ('arialbd.ttf', 'DejaVuSans-Bold.ttf'):
            try:
                return ImageFont.truetype(name, size * _S)
            except OSError:
                pass
        return ImageFont.load_default(size=size * _S)


@lru_cache(maxsize=512)
def _fit(lines, size, limit, script=''):
    """Keep the point size consistent across lines, condense before scaling."""
    # Bahnschrift lacks the mathematical minus and the direction arrows.
    use_ui = bool(script) or any(c in '−←↑→↓' for line in lines for c in line)
    if use_ui:
        # CJK characters use a full em. Estimate first to avoid loading a whole
        # series of large font collections for longer strings.
        sample = _ui_font(script, size * _S, 'arialbd.ttf')
        width = max(sample.getlength(line) for line in lines)
        if width:
            size = max(11, min(size, round(size * limit * _S / width)))
    for points in range(size, min(size, 11) - 1, -1):
        for width in ((100,) if use_ui else (100, 88, 75)):
            font = _ui_font(script, points * _S, 'arialbd.ttf') if use_ui else _font(points, width)
            if all(font.getlength(line) <= limit * _S for line in lines):
                return font
    return font


def _text(draw, lines, centers, size, color, limit=86, script='', max_height=21):
    font = _fit(tuple(lines), size, limit, script)
    for line, mid in zip(lines, centers):
        x0, y0, x1, y1 = font.getbbox(line)
        width, height = x1 - x0, y1 - y0
        if not width or not height:
            continue
        if width > limit * _S or height > max_height * _S:
            # Fit even an unusually long translation or an accented capital.
            mask = Image.new('L', (width, height))
            ImageDraw.Draw(mask).text((-x0, -y0), line, fill=255, font=font)
            mask = mask.resize((min(width, limit * _S), min(height, max_height * _S)),
                               Image.Resampling.LANCZOS)
            draw.bitmap((round(48 * _S - mask.width / 2), round(mid * _S - mask.height / 2)),
                        mask, fill=color)
        else:
            draw.text((48 * _S - (x1 + x0) / 2, mid * _S - (y1 + y0) / 2),
                      line, fill=color, font=font)


def _lines(label, script):
    """Respect explicit breaks, otherwise balance long captions over two rows."""
    lines = label.splitlines()
    if len(lines) > 1:
        return [lines[0], ' '.join(lines[1:])]
    if not lines or len(label) <= (5 if script else 10):
        return lines
    if script:
        font = _ui_font(script, 16 * _S, 'arialbd.ttf')
        if font.getlength(label) <= 86 * _S:
            return lines
    cuts = [i for i in range(2, len(label)-1) if label[i].isspace()]
    if not cuts and script == 'ja':
        # Keep a katakana word such as ブレーキ together after its kanji prefix.
        cuts = [i for i in range(2, len(label)-1)
                if '\u30a1' <= label[i] <= '\u30fa' and not _KANA.match(label[i-1])]
    if not cuts and script:
        cuts = [i for i in range(2, len(label)-1)
                if _CJK.search(label[i-1:i+1]) and label[i] not in '、。）」ー＋−']
    if not cuts:
        return lines
    cut = min(cuts, key=lambda i: abs(2*i - len(label)))
    return [label[:cut].rstrip(), label[cut:].lstrip()]


def _draw_icon(d, name, cx, cy, size, ink, bg, white):
    """Draw a pictogram in local 32-unit coordinates."""
    scale = size / 32

    def pt(x, y):
        return (round(cx + (x - 16) * scale), round(cy + (y - 16) * scale))

    def line(*points, w=2.6, fill=ink):
        coords = [pt(*p) for p in points]
        width = max(1, round(w * scale))
        d.line(coords, fill, width=width, joint='curve')
        radius = (width - 1) / 2
        for x, y in (coords[0], coords[-1]):
            d.ellipse((x-radius, y-radius, x+radius, y+radius), fill)

    def box(x0, y0, x1, y1, r=1, fill=ink):
        d.rounded_rectangle((pt(x0, y0), pt(x1, y1)), r * scale, fill)

    def dot(x, y, r, fill=ink):
        d.ellipse((pt(x-r, y-r), pt(x+r, y+r)), fill)

    def arc(x, y, r, start, end, w=2.6, fill=ink):
        d.arc((pt(x-r, y-r), pt(x+r, y+r)), start, end, fill, round(scale * w))

    def poly(*points, fill=ink):
        d.polygon([pt(*p) for p in points], fill)

    def polar(angle, r):
        return 16 + cos(radians(angle)) * r, 16 + sin(radians(angle)) * r

    if name == 'train':
        # Koploper with raised cab, central gangway and three front lights.
        box(6, 1, 26, 19, 5)
        box(3, 10, 29, 28, 4)
        box(8, 4, 24, 10, 2, bg)
        box(15.3, 4, 16.7, 10, 0)
        box(3, 13, 29, 16.2, 0, bg)
        box(10.5, 11, 21.5, 28, 1.8, bg)
        box(11.8, 12.2, 20.2, 26, 1)
        box(13, 15, 19, 26, 0.6, bg)
        box(13, 14, 19, 15.4, 0.5, white)
        for x in (6.8, 25.2):
            dot(x, 21.5, 2.8, bg)
            dot(x, 21.5, 1.7, white)
            box(x-1.6, 26, x+1.6, 30, 0.8)
        box(13.5, 27, 18.5, 30, 0.5)
    elif name in ('speed', 'gauge'):
        arc(16, 16, 14, 145, 395, w=3)
        for a in range(150, 400, 40):
            line(polar(a, 9.5), polar(a, 12.5), w=1.6)
        dot(16, 16, 3.1, white)
        line((16, 16), polar(305, 10.6), fill=white)
        line((10, 25), (22, 25))
    elif name == 'power':
        arc(16, 17, 12, 300, 600, 3.4)
        line((16, 2), (16, 16), w=3.6)
    elif name in ('plus', 'minus'):
        box(3, 13.5, 29, 18.5)
        if name == 'plus':
            box(13.5, 3, 18.5, 29)
    elif name in ('up', 'down', 'left', 'right'):
        angle = radians({'right': 0, 'up': -90, 'left': 180, 'down': 90}[name])
        poly(*[(16 + x*cos(angle) - y*sin(angle),
                16 + x*sin(angle) + y*cos(angle))
               for x, y in [(-14, -3), (3, -3), (-3, -9), (1, -13),
                            (14, 0), (1, 13), (-3, 9), (3, 3), (-14, 3)]])
    elif name in ('brake', 'emergency', 'brake+', 'brake-'):
        arc(16, 16, 15.5, 135, 225)
        arc(16, 16, 15.5, -45, 45)
        dot(16, 16, 10.6)
        if name == 'emergency':
            box(14.5, 9, 17.5, 18, 0.8, bg)
            dot(16, 22, 1.7, bg)
        else:
            dot(16, 16, 8, bg)
            if name in ('brake+', 'brake-'):
                line((11, 16), (21, 16), fill=white)
                if name == 'brake+':
                    line((16, 11), (16, 21), fill=white)
            else:
                dot(16, 16, 3.8, white)
    elif name in ('doorL', 'doorR'):
        left = name == 'doorL'
        x = 14 if left else 1
        box(x, 2, x+17, 30, 2)
        for offset in (2, 10):
            box(x+offset, 5, x+offset+5, 14, 1, bg)
        box(x+8, 3, x+9, 30, 0, bg)
        z, sign = (1, 1) if left else (31, -1)
        poly((z, 16), (z+sign*7, 9), (z+sign*7, 13.5), (z+sign*11, 13.5),
             (z+sign*11, 18.5), (z+sign*7, 18.5), (z+sign*7, 23), fill=white)
    elif name in ('lock', 'unlock'):
        arc(16, 10, 8, 180, 360, 3.2)
        line((9.6, 10), (9.6, 15), w=3.2)
        if name == 'lock':
            line((22.4, 10), (22.4, 15), w=3.2)
        box(4, 13, 28, 30, 2)
        dot(16, 20, 2.7, bg)
        line((16, 20), (16, 25), fill=bg)
    elif name == 'horn':
        box(1, 12, 9, 20, 1)
        poly((7, 12), (18, 5), (18, 27), (7, 20))
        arc(16, 16, 9, -50, 50)
        arc(16, 16, 15, -50, 50)
    elif name == 'bell':
        dot(16, 27, 3.7)
        dot(16, 4, 2.4)
        dot(16, 14, 9.8)
        poly((6.3, 14), (25.7, 14), (26.5, 20), (30, 24), (2, 24))
        line((3, 24), (29, 24))
        line((9.6, 14), (10.4, 11.6), (12, 10), w=1.7, fill=bg)
    elif name in ('light', 'beamL', 'beamR', 'tail'):
        if name == 'tail':
            for x in (8, 24):
                dot(x, 16, 7.3)
                dot(x, 16, 5, bg)
                dot(x, 16, 3, white)
        else:
            rev = name == 'beamR'
            x = 15 if rev else 17
            sign = 1 if rev else -1
            start = 90 if rev else -90
            arc(x, 16, 13, start, start+180)
            line((x, 4), (x, 28))
            for y in (7, 13, 19, 25):
                line((x+5*sign, y), (x+15*sign, y+(2 if name == 'light' else 0)))
    elif name == 'cab':
        box(1, 3, 31, 26, 5)
        for x in (4, 17.5):
            box(x, 6, x+10.5, 18, 1.5, bg)
        box(3, 21, 29, 24, 1, bg)
        dot(8, 22.5, 1)
        dot(12, 22.5, 1)
        line((4, 29), (28, 29))
    elif name == 'bulb':
        dot(16, 12, 10)
        box(11.2, 17, 20.8, 24, 1)
        line((12, 27), (20, 27), w=2)
        line((14, 30), (18, 30), w=2)
        line((12, 12), (16, 16), (20, 12), w=2, fill=bg)
        line((16, 16), (16, 21), w=2, fill=bg)
    elif name == 'wiper':
        arc(16, 28, 25, 235, 305)
        line((2.5, 8), (9, 26), (23, 26), (29.5, 8))
        dot(16, 26, 3, white)
        line((16, 26), (11, 11), fill=white)
        line((7, 14), (19, 8), w=3.1, fill=white)
    elif name == 'key':
        dot(10, 10, 9)
        dot(10, 10, 4.5, bg)
        line((15, 15), (29, 29), w=4)
        line((26, 26), (30, 22), w=3.5)
        line((21, 21), (24, 18), w=3.5)
    elif name == 'settings':
        for a in range(0, 360, 45):
            line(polar(a, 10), polar(a, 13), w=5)
        dot(16, 16, 11.6)
        dot(16, 16, 5.3, bg)
    elif name == 'menu':
        for x in (3, 18):
            for y in (3, 18):
                box(x, y, x+11, y+11, 2)
    elif name == 'levers':
        for x, y in ((5, 10), (16, 22), (27, 15)):
            line((x, 3), (x, 29), w=2)
            box(x-4, y-3.5, x+4, y+3.5, 1.5, white)
            line((x-2, y), (x+2, y), w=1.5, fill=bg)
    elif name == 'hud':
        box(1, 4, 31, 28, 3)
        box(3.5, 6.5, 28.5, 25.5, 1, bg)
        arc(11, 21, 6, 180, 360, 2, white)
        line((11, 21), (13, 18), w=1.5, fill=white)
        line((20, 10), (25, 10), w=1.8)
        line((20, 14), (25, 14), w=1.8)
        line((20, 18), (23, 18), w=1.8)
    elif name == 'back':
        line((13, 5), (3, 14), (13, 23), w=3.6)
        line((4, 14), (22, 14), w=3.6)
        arc(22, 20, 7.8, -90, 90, 3.6)
        line((22, 26), (18, 26), w=3.6)
    elif name in ('next', 'prev'):
        for x in (4, 16):
            a, b = (x, x+11) if name == 'next' else (x+11, x)
            line((a, 6), (b, 16), (a, 26), w=3.6)
    elif name == 'camera':
        box(1, 7, 31, 28, 3)
        box(9, 3, 23, 10, 2)
        dot(16, 17.5, 8.5, bg)
        dot(16, 17.5, 5.5)
        dot(27, 11, 1.4, bg)
    elif name == 'map':
        for x, lo, hi in [(1, 7, 3), (11.5, 3, 7), (22, 7, 3)]:
            poly((x, lo), (x+8.5, hi), (x+8.5, hi+22), (x, lo+22))
    elif name == 'pause':
        for x in (6, 19):
            box(x, 3, x+7, 29)
    elif name == 'check':
        line((3, 17), (12, 26), (29, 6), w=4.5)
    elif name == 'bolt':
        poly((16, 1), (26, 1), (18, 13), (28, 13), (8, 31), (13, 18), (4, 18))
    elif name == 'fan':
        for a in range(0, 360, 90):
            dot(*polar(a, 10), 5.5)
            poly((16, 16), polar(a+29, 11), polar(a-30, 11), polar(a-30, 5))
        dot(16, 16, 4.5, bg)
        dot(16, 16, 2.6, white)
    elif name == 'pantograph':
        line((2, 2), (30, 2), w=1.7)
        line((7, 6), (25, 6))
        line((17, 6), (6, 16), (23, 26))
        line((5, 28), (27, 28), w=3)
    elif name == 'warning':
        poly((16, 1), (32, 29), (0, 29))
        box(14.5, 10, 17.5, 20, 1, bg)
        dot(16, 24, 1.7, bg)
    elif name == 'link':
        for x, y, s in ((22, 10, 1), (10, 22, -1)):
            arc(x, y, 8, -135 if s == 1 else 45, 45 if s == 1 else 225, 3)
            for k in (-4.6, 4.6):
                line((x+k, y+k), (x+k-5*s, y+k+5*s), w=3)
        line((10, 22), (22, 10), w=3, fill=white)
    elif name == 'play':
        poly((7, 2), (30, 16), (7, 30))
    elif name == 'reset':
        arc(16, 16, 14, -100, 202, 3)
        poly((2, 3), (2, 15), (14, 11))
    elif name == 'stop':
        box(4, 4, 28, 28, 3)
    elif name == 'moon':
        dot(16, 16, 14)
        dot(22, 10, 13, bg)
    elif name == 'sun':
        dot(16, 16, 8)
        for a in range(0, 360, 45):
            line(polar(a, 11), polar(a, 14.5))
    elif name == 'seat':
        line((4, 4), (8, 22), (26, 22), w=4)
        line((11, 28), (23, 28), w=3.5)
        line((17, 22), (17, 28), w=4)
        line((14, 15), (24, 15), w=3)
        line((15, 15), (15, 21))
    else:
        return False
    return True


@lru_cache(maxsize=32)
def _digit(char, condensed):
    """Fixed cells stop adjacent digits shifting as the speed changes."""
    font = _font(65, 75 if condensed else 100)
    cell = 10 if char in '.,' else (28 if condensed else 36)
    mask = Image.new('L', (52 * _S, 71 * _S))
    _, y0, _, y1 = font.getbbox('0')
    ImageDraw.Draw(mask).text((2*_S, (71*_S - y1 - y0) / 2),
                              char, font=font, fill=255)
    x0, _, x1, _ = mask.getbbox()
    mask = mask.crop((x0, 0, x1, mask.height))
    width = min(cell - 3, round(mask.width / _S))
    mask = mask.resize((width, 71), Image.Resampling.LANCZOS)
    return cell, mask


@lru_cache(maxsize=96)
def _strip(detail, ink, bg, script=''):
    out = Image.new('RGB', (96 * _S, 25 * _S), ink)
    _text(ImageDraw.Draw(out), [detail], [12], 20 if script else 21, bg,
          limit=82, script=script, max_height=20)
    return out.resize((96, 25), Image.Resampling.LANCZOS)


@lru_cache(maxsize=96)
def _face(label, icon, bg, ink, fg, detail, script='', navigation=False):
    """Reuse the pictogram and caption when only a gauge value changes."""
    out = Image.new('RGB', (96 * _S, 96 * _S), bg)
    d = ImageDraw.Draw(out)
    lines = _lines(label, script)
    if not lines and not icon and not detail:
        return out.resize((96, 96))
    top, bottom = (6 if navigation else 1, 69) if detail else (6, 93)
    height = bottom - top
    gap = 20 if detail else 24
    size = 22 if detail else 26
    pic = min(54 if lines else 72, height - gap * len(lines) - 4)
    cy = top + pic / 2 + 2 if lines else top + height / 2
    if icon and _draw_icon(d, icon, 48*_S, cy*_S, pic*_S, ink, bg, fg):
        mid = top + 2 + pic + (height - 2 - pic) / 2
    else:
        mid = top + height / 2
        gap = 27 if detail else 32
        size = 31 if detail else 36
    if lines:
        centers = [mid + (idx - (len(lines)-1)/2) * gap for idx in range(len(lines))]
        max_height = gap - 2 if len(lines) > 1 else size
        _text(d, lines, centers, min(size, max_height) if script else size, fg,
              script=script, max_height=max_height)
    return out.resize((96, 96), Image.Resampling.LANCZOS)


def render(label, icon='', tone='blue', detail='', active=False,
           pressed=False, disabled=False, navigation=False):
    """Return one upright 96 × 96 RGB key bitmap."""
    if label == '' and not icon and not detail:
        return Image.new('RGB', (96, 96), 'black')
    bg, ink = _COLORS.get(tone, _COLORS['blue'])
    fg = _WHITE
    if disabled:
        bg, ink, fg = '#151D2B', '#6A7E96', '#A3B4C7'
    elif pressed:
        bg, ink, fg = _WHITE, _DARK, _DARK
    elif active:
        bg, ink, fg = ink, _DARK, _DARK
    if icon.startswith('fleet:'):
        from train_art import portrait
        result = Image.new('RGB',(96,96),bg)
        art = portrait(icon[6:]).copy()
        pen = ImageDraw.Draw(art)
        tag = str(detail).upper()
        font = _fit((tag,), 11, 42)
        width = round(font.getlength(tag))
        pen.rounded_rectangle((376-width-20,6,382,62),radius=10,fill='#081b30')
        pen.text((369,34),tag,fill=_WHITE,font=font,anchor='rm')
        result.paste(art.resize((96,64),Image.Resampling.LANCZOS),(0,5))
        result.paste(_strip(label.upper(),fg,bg,''),(0,70))
        if navigation:result.paste(ink,(0,0,96,4))
        if active or pressed:
            ImageDraw.Draw(result).rectangle((0,3,95,95),outline='#ffcf21' if active else _WHITE,width=2)
        return result
    label = normalize('NFC', str(label).strip().upper())
    detail = normalize('NFC', str(detail).strip().upper()) if detail is not None else ''
    digits = label.replace(',', '.').replace('.', '', 1)
    if (not icon and detail and digits.isascii()
            and digits.isdigit() and len(digits) <= 3):
        out = Image.new('RGB', (96, 96), bg)
        glyphs = [_digit(ch, len(digits) == 3) for ch in label]
        x = (96 - sum(cell for cell, _ in glyphs)) // 2
        for cell, mask in glyphs:
            left = x + (cell - mask.width) // 2
            out.paste(fg, (left, 0, left + mask.width, 71), mask)
            x += cell
    else:
        out = _face(label, icon, bg, ink, fg, bool(detail), _script(label), navigation).copy()
    if detail:
        out.paste(_strip(detail, ink, bg, _script(detail)), (0, 71))
    if navigation:
        out.paste(ink,(0,0,96,4))
    return out


def clear_cache():
    """Release cached bitmaps and typefaces, for example after a language change."""
    for cached in (_face, _strip, _digit, _fit, _font, _ui_font):
        cached.cache_clear()


def logo():
    """Return a high-resolution RGB source for the Windows shortcut."""
    bg, ink = _COLORS['yellow']
    out = Image.new('RGB', (1024, 1024), bg)
    _draw_icon(ImageDraw.Draw(out), 'train', 512, 518, 952, ink, bg, _WHITE)
    return out.resize((256, 256), Image.Resampling.LANCZOS)
