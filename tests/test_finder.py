"""The finder follows drawable keys in offline cabs, without firing any of them."""
from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

import cab
import finder
import i18n
from demo import Demo
from profiles import CATALOG, UNKNOWN
from tools.train_catalog import snapshot


def train(short, side='F'):
    p = next(p for p in CATALOG if p['short'] == short)
    return p, snapshot(p, p['aliases'][0], side)


class FinderTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.get_language())
        i18n.set_language('nl')

    def test_all_profiles_reachable_once_and_bound_to_real_keys(self):
        self.assertEqual(len(CATALOG), 46)
        for p in CATALOG:
            side = 'S' if p['short'].startswith('153') else 'R' if p['short'] in ('BR 294','BR 363') else 'F'
            cases = [Demo(p).snapshot, *(snapshot(p, actor, side) for actor in p['aliases'])]
            for d in cases:
                with self.subTest(train=p['name'], actor=d.get('class'), demo=d.get('demo')):
                    pages, expected = {}, set()
                    todo = ['menu']
                    while todo:
                        page = todo.pop()
                        if page in pages:
                            continue
                        pages[page] = cab.build(page, p, d, 'Demo', 72)
                        for k in pages[page]:
                            if not k.action:
                                continue
                            if k.action[0] == 'page':
                                if k.action[1] in ('menu','lang','deck','fleet'):
                                    continue
                                if k.action[1] != 'pis':
                                    todo.append(k.action[1])
                            if k.action[0] not in ('pick','auto','config','fleet','launch'):
                                expected.add(k.action)
                    result = finder.entries(p, d, 'Demo', 72)
                    self.assertCountEqual([e.key.action for e in result], expected)
                    for e in result:
                        self.assertEqual(e.key, pages[e.page][e.index])
                    self.assertEqual(finder.search(result, '  '), result)
                    stop = next(e for e in result if e.key.action[0] == 'emergency')
                    self.assertEqual((stop.page,stop.index), ('rijden',31))

    def test_empty_and_unknown(self):
        self.assertEqual(finder.entries(UNKNOWN, {}), [])
        self.assertEqual(finder.entries(None, None), [])
        self.assertEqual(finder.search([], 'A'), [])
        items = finder.entries(UNKNOWN, {'speed': 0.})
        self.assertTrue(finder.search(items, 'CTRL+1'))
        self.assertFalse(finder.search(items, 'ATBAcknowledge'))
        self.assertEqual(finder.search(items, 'Backspace')[0].key.action, ('emergency',))
        self.assertFalse(finder.search(finder.entries(*train('ICMm 3')), 'Backspace'))

    def test_names_shortcuts_signs_and_hidden_duplicates(self):
        items = finder.entries(*train('ICMm 3'))
        find = lambda text: finder.search(items, text)
        for text, action in (
            ('parkeerrem', 'HandbrakeController'), ('Parking Brake', 'HandbrakeController'),
            ('rijrichting', 'Reverser'), ('direction', 'Reverser'),
            ('verlichting reizigers', 'TrainLights'), ('cabinelicht', 'CabLight'),
            ('ATB kwit', 'ATBAcknowledge'), ('atb acknowledge', 'ATBAcknowledge'),
            ('seinpost', 'ContactSignaller'), ('tyfoon hoog', 'HornHigh'),
            ('CTRL+1', 'CTRL+1'), ('ctrl+-', 'CTRL+-'), ('f3', 'F3')):
            with self.subTest(text=text):
                self.assertEqual(find(text)[0].key.action[1], action)
        for query,index in (('Tractie −',24),('Tractie +',25),('Noodrem',31)):
            self.assertEqual(find(query)[0].index,index)
        self.assertEqual(find('contactsignaller')[0].page,'rijden')
        self.assertEqual(find('HUD-opties F3')[0].page,'hud')
        with self.assertRaises(FrozenInstanceError):
            items[0].index = 30

    def test_current_language_plus_dutch_and_english(self):
        p,d = train('ICMm 3')
        for language in i18n.LANGUAGES:
            i18n.set_language(language)
            with self.subTest(language=language),patch('i18n.set_language',side_effect=AssertionError):
                items = finder.entries(p,d)
                for term in ('Achteruit', 'Reverse', i18n.tr('Achteruit')):
                    chosen = finder.search(items, term)[0]
                    self.assertEqual((chosen.page, chosen.index), ('rijden',18))
                    self.assertEqual(chosen.page_label, i18n.tr('Rijden'))
                    self.assertEqual(chosen.label, i18n.tr('Achteruit'))
                brake = finder.search(items, 'handbrake')[0]
                self.assertEqual(brake.detail, i18n.tr(brake.key.detail))
                if language == 'de':
                    self.assertEqual(finder.search(items,'ruckwarts')[0],chosen)

    def test_context_switches_and_no_transient_pages(self):
        p,d = train('SNG 3')
        d.update(pis_screen=True,pis_cursor=True,pis_edit=True,pis_choices=('Zwolle',))
        with patch.object(cab, 'build', wraps=cab.build) as build:
            items = finder.entries(p,d)
        pages = [c.args[0] for c in build.call_args_list]
        self.assertEqual(len(set(pages)),len(pages))
        self.assertFalse(set(pages) & {'pis','pis_letters','pis_results','deck','lang','fleet'})
        self.assertEqual(finder.search(items,'PIS')[0].key.action,('page','pis'))
        self.assertFalse(finder.search(items,'Zwolle'))
        self.assertTrue(any(e.page=='sng' for e in finder.search(items,'ParkApply')))
        p,d = train('802 ×5')
        self.assertTrue(finder.search(finder.entries(p,d),'ReleaseLeft'))
        d.update(DoorInterlock=False,DoorFL=1)
        items = finder.entries(p,d)
        self.assertFalse(finder.search(items,'ReleaseLeft'))
        self.assertTrue(finder.search(items,'CloseLeft'))
        self.assertTrue(any(e.page=='deuren' for e in items))
        self.assertFalse(any(e.page=='deuren' for e in finder.entries(p,{'speed':0.})))
        p,d = train('8F TTC')
        self.assertTrue(finder.search(finder.entries(p,d),'FireboxDoor'))
        self.assertFalse(finder.search(finder.entries(p,{'speed':0.}),'FireboxDoor'))


if __name__ == '__main__':
    unittest.main()
