"""Shared projection tests. No game, hardware, GUI or network."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from cab import build, PAGES
from layout import Key, nav
from xl_panel import Panel, NAV, checklist, locations, project, owned
from profiles import CATALOG
from booklet import export, maps
from i18n import LANGUAGES, set_language, get_language, tr
from keyart import render
import finder
import simulator
from tests.test_live_pages import confirmed

class PanelTest(unittest.TestCase):
    def setUp(self):
        self.x=Panel()
        self.addCleanup(self.x.close)
        self.addCleanup(set_language,get_language())

    def tap(self,i):
        self.x.down(i)
        self.x.up(i)

    def test_stripe_depends_on_route_not_caption_or_detail(self):
        for detail in ('','0%'):
            for active in (True,False):
                a=nav('A','train','menu',active=active,detail=detail)
                b=Key('A','train','blue',('key','A'),detail,active)
                for pressed in (False,True):
                    top=lambda k:render(*k.artwork(pressed)).getpixel((0,0))
                    self.assertNotEqual(top(a),top(b))
                    self.assertEqual(top(b),render(*b.artwork(pressed)).getpixel((0,5)))

    def test_page_switch_wrap_and_reset(self):
        x=self.x
        self.tap(5)
        self.assertEqual(x.page,'rijden')
        self.tap(30)
        self.assertEqual(x.sheet,len(x.sheets())-1)
        self.tap(31)
        self.assertEqual(x.sheet,0)
        self.tap(31)
        self.tap(0)
        self.assertEqual((x.sheet,x.page),(0,'menu'))
        self.tap(29)
        self.assertEqual(x.page,'fleet')
        self.assertFalse(x.keys()[30].action)
        self.assertFalse(x.keys()[31].action)

    def test_demo_percent_taps_and_original_notches(self):
        x=self.x
        x.practice(CATALOG[1])
        self.tap(5)
        for i in (12,12,11,11,9):self.tap(i)
        self.assertAlmostEqual(x.d['Throttle'],.21)
        self.assertEqual(x.keys()[10].detail,'21%')
        for _ in range(10):self.tap(12)
        self.assertEqual(x.d['Throttle'],1)
        self.tap(8)
        self.assertAlmostEqual(x.d['Throttle'],.9)
        self.tap(10)
        for i in (20,19,19,17):self.tap(i)
        self.assertEqual(x.keys()[18].detail,'11%')
        self.assertEqual(x.d['Throttle'],0)
        self.tap(16)
        self.assertEqual(x.keys()[18].detail,'1%')
        self.tap(17)
        self.assertEqual(x.keys()[18].detail,'0%')
        x.practice(next(p for p in CATALOG if p['short']=='XC 220'))
        x.goto('rijden')
        self.assertFalse(any(k.label=='+1%' for k in x.keys()))

    def test_axis_takeover_and_return(self):
        x=self.x
        x.goto('rijden')
        cfg={'enabled':True,'axes':{'power':('X',0,1)}}
        def sample(n):x.panel.sample(('test',{'X':n},set()),cfg,n+1)
        sample(0)
        original=x.keys()[11].action
        self.assertTrue(original)
        sample(.04)
        self.assertIn('power',x.panel.armed)
        self.assertTrue(any('TSC-X' in k.detail for k in x.keys()))
        self.assertTrue(x.keys()[20].action)
        self.assertTrue(x.keys()[4].action)
        for pg in ('menu','rijden','standen','opstart'):
            x.goto(pg)
            for keys in x.sheets():
                self.assertFalse(any(owned(x,k.action) for k in keys))
        frozen=x.d['Throttle']
        x.down(11,original)
        x.axis('power',1)
        self.assertEqual(frozen,x.d['Throttle'])
        x.panel.detach()
        x.goto('rijden')
        self.assertEqual(x.keys()[11].action,original)

    def test_all_profiles_reachable_and_finder_matches(self):
        for p in CATALOG:
            x=self.x
            x.practice(p)
            self.assertTrue(0<len(checklist(p))<=15)
            sheets=maps(p,x.d)
            for title,route,keys in sheets:
                self.assertEqual(len(keys),32)
                self.assertEqual(keys[0].detail,p['short'])
                for i,(dest,_) in NAV.items():self.assertEqual(keys[i].action,('page',dest))
                self.assertTrue(route.startswith(tr('Menu')+' (A1)'))
                self.assertEqual(keys[4].action,('emergency',))
            results=finder.entries(p,x.d,'Demo')
            mapped=locations(x,results)
            self.assertEqual(len(results),len(mapped),p['short'])
            for item in mapped:
                x.goto(item.page)
                x.sheet=item.sheet
                self.assertEqual(x.keys()[item.index],item.key)

    def test_live_cab_actions_retained(self):
        for p in CATALOG:
            with patch.object(simulator,'key_path',return_value=Mock(read_text=lambda **kw:'')):
                client=simulator.Sim()
            try:
                d,_=confirmed(client,p,p['aliases'][0],'F')
                original=set()
                pages=['menu']
                for page in pages:
                    for k in build(page,p,d,'TSW 7'):
                        if not k.action or k.action==('fleet',):continue
                        original.add(k.action)
                        if k.action[0]=='page' and k.action[1] not in pages:pages.append(k.action[1])
                projected={k.action for _,_,keys in maps(p,d) for k in keys}
                self.assertFalse(original-projected,(p['short'],original-projected))
            finally:client.close()

    def test_fine_steps_reach_only_confirmed_simulator_inputs(self):
        from controller import Control
        for p in CATALOG:
            with patch.object(simulator,'key_path',return_value=Mock(read_text=lambda **kw:'')):
                client=simulator.Sim()
            try:
                d,_=confirmed(client,p,p['aliases'][0],'F')
                keys=project('rijden',p,d,build('rijden',p,d),'TSW',65)[0]
                for i in (11,19):
                    k=keys[i]
                    if k.label!='+1%' or not k.action:continue
                    op,name,grid,delta,wrap=k.action
                    self.assertTrue(set(grid)<=set(client.options(name)),p['short'])
                    self.assertNotIn(1.05,client.options(name))
                    if p['short']=='SNG 3':
                        control=Control(client,Mock())
                        try:
                            with patch('controller.active_game',return_value=True):
                                control.perform(i,k.action,client.identity)
                                expected=.01 if i==11 else -.009
                                self.assertEqual(client._request.patches[-1],('MasterController',expected))
                                client._request.positions['MasterController']=0.
                        finally:control.close()
            finally:client.close()

    def test_fleet_portraits_and_selection(self):
        from train_art import card, portrait
        from profiles import GROUPS
        x=self.x
        selected=set()
        tiles=set()
        for region in GROUPS:
            x.region=region
            x.goto('fleet')
            for n,keys in enumerate(x.sheets()):
                for i,key in enumerate(keys):
                    if not key.icon.startswith('fleet:'):continue
                    name=key.icon[6:]
                    self.assertEqual(key.action,('pick',name))
                    self.assertEqual(portrait(name).size,(384,256))
                    self.assertEqual(card(name,315,422).size,(315,422))
                    tile=render(*key.artwork())
                    self.assertEqual(tile.size,(96,96))
                    tiles.add(tile.tobytes())
                    x.goto('fleet')
                    x.sheet=n
                    self.tap(i)
                    self.assertEqual(x.p['name'],name)
                    selected.add(name)
        self.assertEqual(selected,{p['name'] for p in CATALOG})
        self.assertEqual(len(tiles),46)

    def test_startup_briefing(self):
        from briefing import briefing, print_steps
        from demo import Demo
        set_language('nl')
        for p in CATALOG:
            name=p['short']
            data=Demo(p).snapshot
            title,groups=briefing(p,data)
            self.assertIn(name,title)
            self.assertEqual(len(groups),4)
            story=' '.join(s for heading,paras in groups for s in paras)
            if p['freight']:self.assertNotIn('reizigers',story)
            if name=='SNG 3':
                self.assertIn('Licht → Trein aan',story)
                self.assertIn('parkeerrem',story)
            if p['icm']:
                self.assertIn('rempen',story)
                self.assertIn('Licht → Reizigers',story)
            if name=='Arrow III':
                self.assertNotIn(('Motor aan','opstart'),list(print_steps(p)))
            for lang in LANGUAGES:
                set_language(lang)
                self.assertTrue(all(paras for _,paras in briefing(p,data)[1]))
            set_language('nl')

    def test_story_buttons_follow_real_demo_navigation(self):
        from story_keys import instructions
        x=self.x
        for p in CATALOG:
            x.practice(p)
            paths={}
            maps(p,x.d,x.level,x,paths)
            _,groups=instructions(p,x.d,paths)
            for _,blocks in groups:
                for _,rows in blocks:
                    for trail,buttons,note,choice in rows:
                        if not trail:
                            self.assertTrue(note)
                            continue
                        x.goto('menu')
                        for i,k in trail:
                            self.assertEqual(x.keys()[i],k,p['short'])
                            self.tap(i)
                        for i,k in buttons:
                            self.assertEqual(x.keys()[i],k,p['short'])
                            self.assertFalse(k.navigation)
                        if choice:self.assertTrue(all(k.label in ('Links','Rechts') for i,k in buttons))

    def test_local_print_view_matches_maps(self):
        x=self.x
        x.practice(CATALOG[1])
        with tempfile.TemporaryDirectory() as folder:
            for lang in LANGUAGES:
                set_language(lang)
                x.goto('rijden')
                snapshot=dict(x.d)
                path=export(x,Path(folder))
                text=path.read_text(encoding='utf-8')
                self.assertEqual(text.count('<main>'),len(maps(x.p,x.d)))
                self.assertEqual(text.count('src="data:image/png;base64,'),32*text.count('<main>')+text.count('<figure>'))
                self.assertGreater(text.count('<figure>'),18)
                from base64 import b64encode
                from booklet import key_png
                for key in x.keys():
                    self.assertIn(b64encode(key_png(key)).decode('ascii'),text)
                self.assertIn('<section class="story">',text)
                self.assertIn('window.print()',text)
                self.assertIn(tr('Volgende')+' (H4)',text)
                self.assertNotIn('×1</strong>',text)
                self.assertIn(tr('Volgende')+' (H4) ×2',text)
                for _,route,keys in maps(x.p,x.d):
                    x.goto('menu')
                    for step in route.split(' → '):
                        label,code=step.rsplit(' (',1)
                        button,_,count=code.partition(')')
                        i=(int(button[1])-1)*8+ord(button[0])-65
                        for _ in range(int(count[2:]) if count else 1):
                            self.assertEqual(label,' '.join(tr(x.keys()[i].label).split()))
                            self.tap(i)
                    self.assertEqual(x.keys(),keys)
                x.goto('rijden')
                self.assertEqual(x.page,'rijden')
                self.assertEqual(snapshot,x.d)
