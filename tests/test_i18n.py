"""Translation never changes bindings, station names or train identities."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import i18n
from cab import build, PAGES
from desk import Desk
from keyart import render
from profiles import CATALOG


class Languages(unittest.TestCase):
    def setUp(self):
        old=i18n.get_language()
        self.addCleanup(i18n.set_language,old)

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'language.code'
            with patch.object(i18n,'LANG_PATH',path):
                for code in i18n.LANGUAGES:
                    i18n.set_language(code,save=True)
                    self.assertEqual(i18n.initial_language(),code)
                with self.assertRaises(ValueError):i18n.set_language('xx',save=True)
                self.assertEqual(i18n.initial_language(),'ja')
                path.write_text('broken','utf8')
                self.assertIn(i18n.initial_language(),i18n.LANGUAGES)

    def test_hardware_page(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.goto('deck')
        self.assertEqual(desk.keys()[14].action,('page','lang'))
        desk.down(14)
        desk.up(14)
        for i,code in enumerate(i18n.LANGUAGES,8):
            self.assertEqual(desk.keys()[i].label,i18n.LANGUAGES[code])
            desk.down(i)
            desk.up(i)
            self.assertEqual(desk.language_request,code)
            i18n.set_language(code)
            self.assertTrue(desk.keys()[i].active)

    def test_api_ready_is_distinct_from_an_offline_game(self):
        from types import SimpleNamespace
        from profiles import UNKNOWN
        desk=Desk()
        self.addCleanup(desk.close)
        game=SimpleNamespace(status='Offline',online=False)
        with patch.object(desk,'sim',game),patch.object(desk,'demo',None),\
                patch.object(desk,'d',{}),patch.object(desk,'p',UNKNOWN):
            self.assertEqual(desk.keys()[7].action,('launch',))
            disconnected=desk.connection_hint()
            with patch('windows_io.launch',return_value=False):
                desk.down(7)
                desk.up(7)
            self.assertEqual(desk.tip,'Geen API')
            game.status='Koppelen'
            waiting=desk.connection_hint()
            game.online=True
            game.status='Kies rit'
            self.assertFalse(desk.keys()[7].action)
            self.assertEqual(desk.keys()[7].label,'Kies rit')
            ready=desk.connection_hint()
            for language in i18n.LANGUAGES:
                i18n.set_language(language)
                self.assertIn('-HTTPAPI',i18n.tr(disconnected))
                self.assertNotIn('-HTTPAPI',i18n.tr(ready))
                for message in (disconnected,waiting,ready,'Geen API'):
                    if language!='nl':
                        self.assertNotEqual(message,i18n.tr(message))

    def test_installer_locales(self):
        with tempfile.TemporaryDirectory() as temp:
            for number,lang in zip((1043,1033,1031,1036,1034,2052,1041),i18n.LANGUAGES):
                marker=Path(temp)/'RailDeck.install.ini'
                for encoding in ('utf8','utf-16'):
                    marker.write_text(f'[RailDeck]\nScope=user\nLanguage={number}\nVersion=0.1\n',encoding)
                    self.assertEqual(i18n.installer_language(Path(temp)),lang)

    def test_distinct_controls_keep_distinct_key_faces(self):
        desk=Desk()
        self.addCleanup(desk.close)
        for profile in CATALOG:
            desk.practice(profile)
            for page in ('rijden','meters','safety','licht'):
                keys=build(page,profile,desk.d)
                for code in i18n.LANGUAGES:
                    i18n.set_language(code)
                    seen={}
                    for index,key in enumerate(keys):
                        if not key.action:continue
                        # The XL renders uppercase. Repeated shortcuts are fine
                        # only when they trigger the same action.
                        face=(i18n.tr(key.label).upper(),key.icon,key.tone,
                              i18n.tr(key.detail).upper(),key.active)
                        other=seen.setdefault(face,index)
                        if other!=index:
                            with self.subTest(train=profile['name'],page=page,language=code,
                                              keys=(other,index),caption=face[0]):
                                self.assertEqual(keys[other].action,key.action)

    def test_translation_round_trip(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(CATALOG[1])
        for page in ('menu','sng','pis','rijden','licht','opstart','safety'):
            original=build(page,desk.p,desk.d)
            for code in i18n.LANGUAGES:
                i18n.set_language(code)
                self.assertEqual([k.action for k in build(page,desk.p,desk.d)],[k.action for k in original])
                for name in ('Tractie','Bestemming','Taal','Hoofdmenu','Parkeer','Wissers'):
                    self.assertIn(name,i18n._tables[code])
                self.assertEqual(i18n.tr('Zwolle'),'Zwolle')
                self.assertEqual(i18n.tr('Tractie +'),i18n.tr('Tractie')+' +')
                self.assertEqual(i18n.tr('Rem\n3'),i18n.tr('Rem')+'\n3')
                self.assertEqual(i18n.tr('Stel 2'),i18n.tr('Stel')+' 2')
                self.assertTrue(all(i18n.tr(x) for x in PAGES.values()))
                if page=='menu':
                    for k in original:
                        image=render(i18n.tr(k.label),k.icon,k.tone,i18n.tr(k.detail),k.active)
                        self.assertEqual(image.size,(96,96))
