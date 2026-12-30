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

def tap(binding):
    if not active_game():return False
    keys=binding.split('+')
    # Never release a modifier already held on the user's own keyboard.
    keys=[k for k in keys if k not in ('CTRL','SHIFT') or not (user.GetAsyncKeyState({'CTRL':17,'SHIFT':16}[k])&0x8000)]
    try:
        _send(keys,False)
        time.sleep(.095)
    finally:
        _send(keys[::-1],True)
    return True
