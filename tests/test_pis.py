"""Only mocked input. No OS interaction, game or real display required."""
import unittest
from unittest.mock import patch, Mock

from controller import Control
from desk import Desk
from profiles import BY_NAME
from pis import TARGETS, ready
import windows_io

SNG=BY_NAME['NS SNG3 Sprinter']


class DisplayTests(unittest.TestCase):
    def test_edit_feedback_does_not_cover_a_new_button(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(SNG)
        for i in [13,8,11,1,30,11]:
            desk.down(i)
            desk.up(i)
            self.assertFalse(desk.alerts)
            if desk.page=='pis_letters':
                self.assertEqual(desk.keys()[11].label,'K')
        self.assertEqual(desk.tip,'Almere Centrum')
        self.assertEqual(desk.keys()[11].action,('pis','edit'))
        self.assertEqual(desk.d['pis_units'],('Almere Centrum','Groningen'))

    def test_interactive_demo(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(SNG)
        with patch('controller.display_press',side_effect=AssertionError('offline input')):
            def press(op, value):
                key=next(i for i,k in enumerate(desk.keys()) if k.action==(op,value))
                desk.down(key)
                desk.up(key)
            press('page','pis')
            press('pis','unit1')
            press('pis','edit')
            press('pis','letter:Z')
            press('page','pis_results')
            self.assertEqual(desk.keys()[2].label,'Zwolle')
            press('pis','result:2')
            self.assertEqual(desk.d['pis_units'],('Zwolle','Groningen'))
            self.assertEqual(desk.page,'pis')
            press('pis','restore')
            self.assertEqual(desk.d['pis_units'],('Groningen','Groningen'))

    @patch('controller.display_press')
    def test_no_display_no_click(self,press):
        d={'_id':42, 'speed':0., 'pis_screen':True,'pis_cursor':True}
        sim=Mock(profile=SNG,snapshot=d)
        sim.valid.return_value=True
        sim.read.return_value=True
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for key,val in (('speed',.2),('speed',None),('pis_cursor',False),('pis_screen',False)):
            sim.snapshot={**d,key:val}
            self.assertFalse(ready(sim.snapshot))
            ctrl.perform(7,('pis','unit1'),42)
        sim.snapshot=d
        ctrl.perform(7,('pis','edit'),43)
        ctrl.perform(7,('pis','result:25'),42)
        sim.read.return_value=False
        ctrl.perform(7,('pis','edit'),42)
        press.assert_not_called()
        sim.read.return_value=True
        ctrl.perform(7,('pis','edit'),42)
        self.assertEqual(press.call_count,1)
        self.assertEqual(press.call_args.args[0],'edit')

    @patch('windows_io.time.sleep')
    @patch('windows_io.active_game',return_value=True)
    @patch('windows_io.user')
    def test_game_only_and_release(self,api,active,sleep):
        api.GetForegroundWindow.return_value=5
        api.GetAsyncKeyState.return_value=0
        api.WindowFromPoint.return_value=5
        api.SendInput.return_value=1
        def size(hwnd,r):
            r._obj.right,r._obj.bottom=1024,480
            return True
        def cursor(p):
            p._obj.x,p._obj.y=api.SetCursorPos.call_args.args
            return True
        def origin(hwnd,p):
            p._obj.y+=30  # game content starts below the title bar
            return True
        api.GetClientRect.side_effect=size
        api.ClientToScreen.side_effect=origin
        api.GetCursorPos.side_effect=cursor
        for key,point in [('unit1',(467,203)),('edit',(444,305)),('letter:Z',(328,416)),
                          ('result:2',(459,118)),('result:12',(747,159)),('restore',(560,305))]:
            self.assertFalse(windows_io.display_press(key,lambda:False))
            api.SendInput.assert_not_called()
            self.assertTrue(windows_io.display_press(key,lambda:True))
            api.SetCursorPos.assert_called_with(*point)
            self.assertEqual(api.SendInput.call_count,2)
            api.SendInput.reset_mock()
        api.WindowFromPoint.return_value=77
        self.assertFalse(windows_io.display_press('unit1',lambda:True))
        api.SendInput.assert_not_called()
        self.assertEqual(len(TARGETS),58)
