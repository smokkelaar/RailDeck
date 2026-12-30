"""Exercise TSC-X translations in memory, without Tk windows or a device."""
from string import Formatter
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import calibration as cal, i18n, locale_tsc as loc, virtual
else:
    import calibration as cal, i18n, locale_tsc as loc, virtual


def field(value):
    return Mock(get=Mock(return_value=value))


class TSCLanguages(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.get_language())

    def test_columns_and_substitutions(self):
        self.assertEqual(tuple(i18n.LANGUAGES), loc.LANGUAGES)
        self.assertEqual(len(loc._TEXTS), len(loc._ROWS.strip().splitlines()))
        labels = [title for _, title, _ in virtual._KEYS]
        labels += [title for _, title, _, _ in virtual._AXES]
        labels += list(cal.ACTIONS.values()) + list(cal._LEVERS.values())
        labels += ['Kalibreer', 'ACTIEF', 'KIJKEN', cal._AUTO, cal._OFF]
        self.assertFalse(set(labels) - loc._TEXTS.keys())
        for nl, row in loc._TEXTS.items():
            self.assertEqual(len(row), 7, nl)
            fields = {k:'XYZ' for _, k, _, _ in Formatter().parse(nl) if k}
            for language, cell in zip(loc.LANGUAGES, row):
                i18n.set_language(language)
                self.assertTrue(cell.strip(), nl)
                self.assertEqual({k for _, k, _, _ in Formatter().parse(cell) if k}, set(fields), nl)
                self.assertEqual(loc.tr(nl, **fields), cell.format(**fields))

    def test_panel_faces_fit(self):
        # Check actual ink bounds in the standalone Pillow bitmaps.
        original = virtual.ImageDraw.ImageDraw.text
        texts = set()
        def verify(draw, xy, text, **kwargs):
            left, top, right, bottom = draw.textbbox(xy, text, font=kwargs['font'])
            w, h = draw._image.size
            self.assertTrue(0 <= left < right <= w and 0 <= top < bottom <= h, (language, text))
            texts.add(text)
            return original(draw, xy, text, **kwargs)
        for language in loc.LANGUAGES:
            i18n.set_language(language)
            texts.clear()
            with patch.object(virtual.ImageDraw.ImageDraw, 'text', verify):
                virtual._background(True)
                virtual._background(False)
                for role, title, color in (*virtual._KEYS, ('config','Kalibreer',virtual._CYAN)):
                    for state in ('up','down'):
                        virtual._button(role, title, color, state)
                    self.assertIn(loc.tr(title), texts)
            for label in ('ACTIEF','KIJKEN',*cal._LEVERS.values()):
                self.assertIn(loc.tr(label), texts)

    def test_bindings_and_feedback(self):
        dialog = cal.Calibration.__new__(cal.Calibration)
        dialog.enabled = field(True)
        dialog.axes = {'power': (field('X'), [1., 0.]), 'brake': (field('Y'), [0., 1.]),
                       'loco': (field(''), [0., 1.])}
        dialog.live = {'X':.5, 'Y':.4}
        dialog.buttons = {'horn':(field('4'), Mock()), 'ack':(field('1'), Mock())}
        dialog.note = {}
        dialog.learning = None
        for language in loc.LANGUAGES:
            i18n.set_language(language)
            # A device name can happen to match the translated auto label.
            name = loc.tr(cal._AUTO)
            dialog.device, dialog.connected = field(name), True
            self.assertEqual(dialog._config(), dict(enabled=True, device=name,
                axes={'power':['X',1.,0.], 'brake':['Y',0.,1.]}, buttons={'1':'ack','4':'horn'}))
            dialog._learn('horn')
            self.assertIn(loc.tr('Tyfoon'), dialog.note['text'])
            dialog._learn(None)
            dialog.device, dialog.connected = field(''), False
            self.assertEqual(dialog._selected(), '')
            with self.assertRaises(ValueError) as err:
                dialog._config()
            self.assertEqual(str(err.exception), loc.tr('Sluit de TSC-X aan voordat je hem inschakelt.'))


if __name__ == '__main__':
    unittest.main()
