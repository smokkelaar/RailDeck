"""Memory-only checks for XL key artwork and shared fonts. No Tk windows or USB."""

import unittest
from unittest.mock import patch

from PIL import Image, ImageChops

if __package__:
    from . import keyart
else:
    import keyart


NAMES = ('Nederlands', 'English', 'Deutsch', 'Français', 'Español', '简体中文', '日本語')


def glyph(font, character):
    mask = font.getmask(character, mode='L')
    return mask.size, bytes(mask)


def ink_bounds(image):
    background = Image.new(image.mode, image.size, image.getpixel((0, 0)))
    return ImageChops.difference(image, background).convert('L').point(
        lambda value: 255 if value > 32 else 0).getbbox()


class DeckFonts(unittest.TestCase):
    def test_endonyms_in_every_language(self):
        for language in ('nl', 'en', 'de', 'fr', 'es', 'zh', 'ja'):
            with patch.object(keyart, 'get_language', return_value=language):
                for name in NAMES:
                    with self.subTest(language=language, name=name):
                        font = keyart.ui_font(name, 32)
                        missing = glyph(font, '\ufdd0')
                        for character in name:
                            self.assertNotEqual(glyph(font, character), missing, character)
                        key = keyart.render(name, 'settings', 'cyan')
                        self.assertEqual((key.mode, key.size), ('RGB', (96, 96)))
                        self.assertIsNotNone(ink_bounds(key.crop((0, 64, 96, 96))))
                self.assertEqual(keyart.ui_family('简体中文'), 'Microsoft YaHei UI')
                self.assertEqual(keyart.ui_family('日本語'), 'Yu Gothic UI')
                self.assertEqual(keyart.ui_family('TSC-X', 'Arial'), 'Arial')

    def test_ideographs_in_captions_and_status_bars(self):
        for language, words in (('zh', '紧急制动列车速度车门开关驾驶室灯简体中文'),
                                ('ja', '非常ブレーキ速度運転台照明車内灯ドア開閉日本語')):
            with patch.object(keyart, 'get_language', return_value=language):
                self.assertEqual(keyart.ui_family(), keyart.ui_family(words))
                for character in words:
                    with self.subTest(language=language, character=character):
                        script = keyart._script(character)
                        font = keyart._fit((character,), 21, 82, script)
                        self.assertNotEqual(glyph(font, character), glyph(font, '\ufdd0'))
                key = keyart.render(words[:4], 'train', 'yellow', words[4:8])
                for size in (96, 55):
                    scaled = key.resize((size, size), Image.Resampling.LANCZOS)
                    for y0, y1 in ((47, 70), (72, 96)):
                        area = scaled.crop((0, round(y0*size/96), size, round(y1*size/96)))
                        box = ink_bounds(area)
                        self.assertIsNotNone(box)
                        self.assertGreater(box[0], 0)
                        self.assertLess(box[2], size)

    def test_shared_kanji_follow_language_change(self):
        keyart.clear_cache()
        def display(lang):
            with patch.object(keyart, 'get_language', return_value=lang):
                return keyart.render('速度', 'speed', 'blue', '停止')

        zh = display('zh')
        ja = display('ja')
        for y0, y1 in ((0, 71), (71, 96)):
            self.assertIsNotNone(ImageChops.difference(zh, ja).crop((0, y0, 96, y1)).getbbox())
        self.assertEqual(zh.tobytes(), display('zh').tobytes())
        keyart.clear_cache()
        for cached in (keyart._face, keyart._strip, keyart._fit, keyart._ui_font):
            self.assertEqual(cached.cache_info().currsize, 0)

    def test_labels_fit_and_do_not_lose_symbols(self):
        self.assertEqual(keyart._lines('非常ブレーキ', 'ja'), ['非常', 'ブレーキ'])
        self.assertEqual(keyart._lines('牵引\n电机', 'zh'), ['牵引', '电机'])
        self.assertEqual(keyart.render('Français').tobytes(), keyart.render('Franc\u0327ais').tobytes())
        for title in ('ZUGSICHERUNG', 'ÉCLAIRAGE', 'AUSGESCHALTET', 'POTENCIA −',
                      'VITESSE MAXIMALE', '列车制动系统', '非常ブレーキ'):
            with self.subTest(title=title):
                face = keyart.render(title, detail=title)
                for y0, y1 in ((0, 71), (71, 96)):
                    x0, top, x1, bottom = ink_bounds(face.crop((0, y0, 96, y1)))
                    self.assertGreaterEqual(x0, 3)
                    self.assertLessEqual(x1, 93)
                    self.assertGreater(top, 0)
                    self.assertLess(bottom, y1 - y0)
        font = keyart._fit(('−',), 20, 86)
        self.assertNotEqual(glyph(font, '−'), glyph(font, '\ufdd0'))

    def test_large_speed_digits_are_language_independent(self):
        digits = keyart.render('145', detail='km/h').crop((0, 0, 96, 71)).tobytes()
        for detail in ('Limiet', 'Limit', 'Límite', '限速', '速度制限'):
            self.assertEqual(keyart.render('145', detail=detail).crop((0, 0, 96, 71)).tobytes(), digits)
        self.assertIsNone(keyart.render('').getbbox())


if __name__ == '__main__':
    unittest.main()
