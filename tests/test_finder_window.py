"""Only locate a key. No Tk main loop, USB, simulator or keyboard input."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from PIL import ImageChops
from app import App
from desk import Desk
from finder_window import FinderWindow, outlined
from i18n import LANGUAGES, get_language, set_language, tr


class LocateTests(unittest.TestCase):
    def setUp(self):
        self.desk=desk=Desk()
        self.addCleanup(desk.close)
        self.app=App.__new__(App)
        self.app.desk=desk
        self.app.highlight=None
        desk.goto('rijden')
        self.item=SimpleNamespace(page='rijden',index=31,key=desk.keys()[31])
        desk.goto('menu')

    def test_selecting_emergency_only_shows_the_location(self):
        self.desk.down=Mock(side_effect=AssertionError('unexpected press'))
        self.desk.execute=Mock(side_effect=AssertionError('unexpected command'))
        self.app.show_key(self.item,self.desk.generation)
        self.assertEqual(self.desk.page,'rijden')
        self.assertEqual(self.app.priority,(31,))
        self.assertEqual(self.app.highlight[:2],(self.item,self.desk.generation))
        self.assertEqual(self.desk.keys()[31].action,('emergency',))

    def test_never_select_a_result_in_another_cab(self):
        epoch=self.desk.generation
        self.desk.practice(self.desk.pick)
        self.app.show_key(self.item,epoch)
        self.assertEqual(self.desk.page,'menu')
        self.assertIsNone(self.app.highlight)

    def test_changed_action_is_not_highlighted(self):
        self.item.index=26
        self.app.show_key(self.item,self.desk.generation)
        self.assertIsNone(self.app.highlight)

    def test_no_result_does_not_open_a_page(self):
        menu=Mock()
        menu.current.return_value=None
        self.assertEqual(FinderWindow.select(menu),'break')
        menu.close.assert_not_called()
        menu.choose.assert_not_called()

    def test_highlight_expires_and_does_not_mutate_a_cached_tile(self):
        a=self.app
        a.win=Mock()
        a.win.state.return_value='iconic'
        a.mouse=None
        a.show_key(self.item,self.desk.generation)
        end=a.highlight[-1]
        a.draw(end-1)
        marked=a.frames
        a.draw(end+1)
        self.assertIsNone(a.highlight)
        self.assertEqual(marked.bindings,a.frames.bindings)
        self.assertEqual([i for i in range(32) if a.frames[i] is not marked[i]],[31])
        self.assertTrue(ImageChops.difference(marked[31],a.frames[31]).getbbox())
        self.assertFalse(ImageChops.difference(marked[31],outlined(a.frames[31])).getbbox())

    def test_search_text_translated_for_all_seven_languages(self):
        self.addCleanup(set_language,get_language())
        for language in LANGUAGES:
            set_language(language)
            for name in ('Knop zoeken','Toon knop','Kolom','Zoeken'):
                if language!='nl':self.assertNotEqual(name,tr(name))
