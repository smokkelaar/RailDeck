"""Stanier 8F three-position sander, with a memory-only cab and practice desk."""
from unittest import TestCase
from unittest.mock import Mock, patch

import cab
import protection
import simulator
from controller import Control
from desk import Desk
from profiles import identify
from tests.test_live_pages import confirmed


ACTOR = 'RVM_TTC_8F_Engine_C'
TRAIN = identify(ACTOR)
COMMANDS = [('hold','SteamSand',1,0), ('hold','SteamSand',-1,0), ('set','SteamSand',0)]


class SteamSand(TestCase):
    def test_tsc_wiper_cannot_adjust_the_cutoff_wheel(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(TRAIN)
        desk.down=Mock()
        sim=simulator.Sim()
        live,_=confirmed(sim,TRAIN,ACTOR,'')
        for data in (desk.d, live):
            desk.d=data
            for value in (-75, -5, 0, 5, 70, 75):
                with self.subTest(demo=bool(data.get('demo')),wheel=value):
                    data['SteamWheel']=value
                    if value==0:
                        self.assertEqual(cab.build('rijden',TRAIN,data)[13].action[:2],('set','Reverser'))
                    desk.switch('wiper',True)
                    self.assertNotIn('wiper',desk.pressed)
                    desk.switch('wiper',False)
                    desk.down.assert_not_called()

    def test_require_the_8f_lever_and_a_reading(self):
        self.assertNotIn('SteamSand',protection.for_cab(ACTOR,'R'))
        self.assertNotIn('SteamSand',protection.for_cab('RVM_OTHER_8F_Engine_C','F'))
        d = {'_id':(7,ACTOR,'unit',''), 'class':ACTOR, '_profile':TRAIN,
             '_nodes':{'SteamSand':'Sander'}, '_special':{'SteamSand':(-1,0,1)}}
        for change in ({}, {'SteamSand':True}, {'SteamSand':float('nan')}, {'SteamSand':1.01},
                       {'SteamSand':-1.01}, {'SteamSand':0,'_special':{}},
                       {'SteamSand':0,'_special':{'SteamSand':(1,0)}},
                       {'SteamSand':0,'_nodes':{'SteamSand':'Sand'}},
                       {'SteamSand':0,'_id':None}, {'SteamSand':0,'class':'other'}):
            with self.subTest(change=change):
                current={**d,**change}
                keys=cab.build('safety',TRAIN,current)
                self.assertFalse(any(k.action for k in keys[15:18]))
                for page in ('cabine','koppelen'):
                    self.assertFalse(cab.build(page,TRAIN,current)[13].action)
        for value,slot in ((.975,15),(-1,16),(0,17)):
            current=dict(d,SteamSand=value)
            keys=cab.build('safety',TRAIN,current)
            self.assertEqual([k.action for k in keys[15:18]],COMMANDS)
            self.assertEqual([i for i in range(15,18) if keys[i].active],[slot])
            self.assertEqual(keys[10].action,('key','Q'))
            for role in ('release','override'):
                self.assertFalse(keys[cab.TSC_MAP[role][1]].action)
            for page in ('cabine','koppelen'):
                self.assertEqual(cab.build(page,TRAIN,current)[13],keys[15])

    def test_practice_tsc_and_deck_share_one_lever(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(TRAIN)
        desk.goto('safety')
        for role in ('release','override'):
            desk.switch(role,True)
            self.assertFalse(desk.held or desk.pressed)
            desk.switch(role,False)
        desk.switch('sand',True)
        self.assertEqual(desk.d['SteamSand'],1)
        desk.down(16)
        desk.up(16)
        self.assertEqual(desk.d['SteamSand'],1)
        desk.switch('sand',False)
        self.assertEqual(desk.d['SteamSand'],0)
        desk.down(16)
        self.assertEqual(desk.d['SteamSand'],-1)
        desk.down(17)
        self.assertEqual(desk.d['SteamSand'],0)
        desk.up(17)
        desk.up(16)
        self.assertEqual(desk.d['Sander'],0)
        for page in ('cabine','koppelen'):
            desk.goto(page)
            desk.down(13)
            self.assertEqual(desk.d['SteamSand'],1)
            desk.up(13)
            self.assertEqual(desk.d['SteamSand'],0)

    @patch('controller.active_game',return_value=True)
    @patch('controller.tap',side_effect=AssertionError('unexpected key'))
    def test_only_the_signed_input_is_written_and_released(self,*_):
        sim=simulator.Sim()
        self.addCleanup(sim.close)
        d,_=confirmed(sim,TRAIN,ACTOR,'')
        self.assertNotIn('SteamSand',sim.springs)
        keys=cab.build('safety',TRAIN,d)
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for i in (15,16,17):
            ctrl.perform(i,keys[i].action,d['_id'])
            if i==15:
                ctrl.perform(16,keys[16].action,d['_id'])
                ctrl.release(16)
            ctrl.release(i)
        self.assertEqual(sim._request.patches,[('Sander',v) for v in (1,0,-1,0,0)])
