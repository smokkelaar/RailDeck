"""Windows support for driver-triggered keystrokes and launching the Steam copy."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import subprocess
import time
import winreg
import psutil

user=C.WinDLL('user32',use_last_error=True)
user.GetForegroundWindow.restype=W.HWND
user.WindowFromPoint.argtypes=(W.POINT,)
user.WindowFromPoint.restype=W.HWND
user.ClientToScreen.argtypes=(W.HWND,C.POINTER(W.POINT))
user.GetClientRect.argtypes=(W.HWND,C.POINTER(W.RECT))
user.GetWindowThreadProcessId.argtypes=(W.HWND,C.POINTER(W.DWORD))
user.GetWindowThreadProcessId.restype=W.DWORD

def active_game():
    hwnd=user.GetForegroundWindow()
    pid=W.DWORD()
    if not hwnd or not user.GetWindowThreadProcessId(hwnd,C.byref(pid)):return False
    try:
        path=psutil.Process(pid.value).exe().lower()
        return path.endswith(r'\ts2prototype\binaries\win64\trainsimworld.exe') and 'train sim world 7' in path
    except (OSError,psutil.Error):return False

def game_running():
    return any(p.info.get('name','').lower()=='trainsimworld.exe' for p in psutil.process_iter(['name'],ad_value=''))

def launch():
    if game_running():return False
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as steam:
        exe=Path(winreg.QueryValueEx(steam,'SteamExe')[0])
    subprocess.Popen([str(exe),'-applaunch','4678800','-HTTPAPI'],creationflags=subprocess.CREATE_NO_WINDOW)
    return True

class Keyboard(C.Structure):
    _fields_=[('vk',W.WORD),('scan',W.WORD),('flags',W.DWORD),('time',W.DWORD),('extra',C.c_size_t)]

class Mouse(C.Structure):
    _fields_=[('dx',W.LONG),('dy',W.LONG),('data',W.DWORD),('flags',W.DWORD),('time',W.DWORD),('extra',C.c_size_t)]

class Event(C.Union):
    _fields_=[('kb',Keyboard),('mouse',Mouse)]

class Input(C.Structure):
    _fields_=[('kind',W.DWORD),('evt',Event)]

SCAN={'ESC':1,'-':12,'=':13,'BACKSPACE':14,'TAB':15,'Q':16,'T':20,'Y':21,'U':22,'ENTER':28,
      'CTRL':29,'G':34,'SHIFT':42,'SPACE':57,'F1':59,'F3':61,
      'UP':72,'LEFT':75,'RIGHT':77,'DOWN':80,
      **{n:i+2 for i,n in enumerate('1234567890')}}
SCAN.update({k:i for offset,row in ((16,'QWERTYUIOP[]'),(30,"ASDFGHJKL;'"),(44,'ZXCVBNM,./'))
             for i,k in enumerate(row,offset)})
SCAN.update({'0':11,'\\':43,'HOME':71,'PAGEUP':73,'END':79,'PAGEDOWN':81,'INSERT':82,'DELETE':83})
EXTENDED={'UP','LEFT','RIGHT','DOWN','HOME','END','PAGEUP','PAGEDOWN','INSERT','DELETE'}

def _send(names,up):
    actions=(Input*len(names))()
    for i,k in enumerate(names):
        flags=8|(1 if k in EXTENDED else 0)|(2 if up else 0)
        actions[i]=Input(1,Event(kb=Keyboard(0,SCAN[k],flags,0,0)))
    if user.SendInput(len(names),actions,C.sizeof(Input))!=len(names):
        raise OSError('Toets geweigerd door Windows')

def _free_keys(binding):
    # Never release a modifier already held on the user's own keyboard.
    return [k for k in binding.split('+') if k not in ('CTRL','SHIFT') or not (user.GetAsyncKeyState({'CTRL':17,'SHIFT':16}[k])&0x8000)]

def key_down(binding):
    """Hold a game key. The caller must pass the result to key_up."""
    if not active_game():return None
    keys=_free_keys(binding)
    try:_send(keys,False)
    except OSError:
        key_up(keys)
        raise
    return keys

def key_up(keys):
    """Always allowed, also without focus: a key must never stay down."""
    _send(keys[::-1],True)

def tap(binding):
    if not active_game():return False
    keys=_free_keys(binding)
    try:
        _send(keys,False)
        time.sleep(.095)
    finally:
        _send(keys[::-1],True)
    return True


def display_press(target, still_open):
    """Translate a driver's individual SNG display key. Never refocus a window."""
    from pis import TARGETS
    hwnd=user.GetForegroundWindow()
    if not hwnd or not active_game() or target not in TARGETS:return False
    if user.GetAsyncKeyState(1)&0x8000 or user.GetAsyncKeyState(2)&0x8000:return False
    bounds=W.RECT()
    if not user.GetClientRect(hwnd,C.byref(bounds)):return False
    w,h=bounds.right,bounds.bottom
    if h<360 or not 1.33<=w/h<=3.6:return False
    dx,dy=TARGETS[target]
    point=W.POINT(round(w/2+h*dx),round(h/2+h*dy))
    if not (0<=point.x<w and 0<=point.y<h):return False
    if not user.ClientToScreen(hwnd,C.byref(point)) or user.WindowFromPoint(point)!=hwnd:return False
    if user.GetForegroundWindow()!=hwnd or not user.SetCursorPos(point.x,point.y):return False
    # Hover for a few frames. Otherwise the game can select the previous item.
    time.sleep(.105)
    if not still_open():return False
    pos=W.POINT()
    if not user.GetCursorPos(C.byref(pos)) or (pos.x,pos.y)!=(point.x,point.y):return False
    if user.WindowFromPoint(pos)!=hwnd or user.GetForegroundWindow()!=hwnd or not active_game():return False
    if user.GetAsyncKeyState(1)&0x8000 or user.GetAsyncKeyState(2)&0x8000:return False
    def button(flags):
        evt=Input(0,Event(mouse=Mouse(0,0,0,flags,0,0)))
        return user.SendInput(1,C.byref(evt),C.sizeof(Input))==1
    if not button(2):return False
    try:time.sleep(.065)
    finally:released=button(4)
    return released
