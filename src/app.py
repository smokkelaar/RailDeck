"""RailDeck for Windows. Run python app.py --demo, or --auto for TSW 7."""
import ctypes
from functools import lru_cache
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import queue
import sys
import threading
import time
import tkinter as tk

ROOT=Path(__file__).resolve().parent
HOME=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'RailDeck'
if ROOT==HOME:sys.path.insert(0,str(HOME/'lib'))
from PIL import ImageTk
from xl_panel import Panel as Desk, HINT, feedback
from cab import PAGES,Key
from layout import speed_kmh
from calibration import Calibration
from tscx import Reader
from virtual import Virtual
from keyart import render,ui_family,clear_cache
from i18n import tr, set_language, get_language, initial_language
from profiles import CATALOG,UNKNOWN
from release_version import VERSION

draw=lru_cache(550)(render)
BG='#050e19'
NAVY='#071523'
CYAN='#4ee6f3'
GOLD='#ffce42'
WHITE='#f0f7ff'
MUTED='#94abbe'

class DeckFrame(tuple):
    """Keep the rendered tiles and the actions they represent together."""
    def __new__(cls,images,generation,keys):
        frame=super().__new__(cls,images)
        frame.bindings=tuple((generation,key.action) for key in keys)
        return frame

def deck_io(app):
    """The USB thread can come and go without stopping the on-screen cab."""
    try:from device import Device
    except (ImportError,OSError):
        logging.warning('XL-driver ontbreekt')
        return
    while not app.stop.is_set():
        dev=None
        try:
            dev=Device()
            prev=[None]*32
            visible=[None]*32
            ix=0
            bright=None
            ready=False
            while not app.stop.is_set():
                status=dev.read()
                if status is not None:
                    # Preserve every release. A down event must match the
                    # action last delivered to this individual physical key.
                    app.events.put(({i:visible[i] for i in status},status))
                if app.desk.level!=bright:
                    bright=app.desk.level
                    dev.brightness(bright)
                frames=app.frames
                if not frames:continue
                bindings=getattr(frames,'bindings',None)
                work=0
                t=time.monotonic()
                # Preserve press feedback, then send the speed tile before the
                # rest of a page change. Skip any images already on the XL.
                for i in dict.fromkeys((*app.priority,1,*((ix+j)%32 for j in range(32)))):
                    if frames[i] is prev[i]:
                        if bindings:visible[i]=bindings[i]
                        continue
                    dev.draw(i,frames[i])
                    prev[i]=frames[i]
                    visible[i]=bindings[i] if bindings else None
                    ix=(i+1)%32
                    work+=1
                    if work>=4 or time.monotonic()-t>.015:break
                if not ready and all(k is not None for k in prev):
                    ready=True
                    logging.info('XL verbonden, 32 toetsen geladen')
                    app.linked=True
        except Exception as exc:
            if app.linked:logging.warning('XL losgekoppeld (%s)',type(exc).__name__)
        finally:
            app.linked=False
            if dev:
                try:dev.close()
                except OSError:pass
            if not app.stop.is_set():app.events.put((None,set()))
        app.stop.wait(1.7)

class App:
    def __init__(self,auto=False,screen=False):
        self.screen=screen
        self.win=w=tk.Tk()
        w.title('RailDeck    •    TSW 7    •    '+VERSION+'    •    XL preview')
        w.configure(background=BG)
        w.resizable(False,False)
        if (ROOT/'RailDeck.ico').exists():w.iconbitmap(str(ROOT/'RailDeck.ico'))
        w.protocol('WM_DELETE_WINDOW',self.finish)
        self.stop=threading.Event()
        self.events=queue.SimpleQueue()
        self.linked=False
        self.priority=()
        self.frames=[]
        self.prev=[None]*32
        self.images=[None]*32
        self.pressed=set()
        self.mouse=None
        self.cursor=None
        self.finder=None
        self.highlight=None
        self.display=[]
        self.lastcheck=0
        self.laststatus=None
        self.lastdraw=0
        self.desk=Desk(auto)
        self.config={}
        self.config_path=HOME/'controls.local.json'
        try:
            cfg=json.loads(self.config_path.read_text('utf8'))
            if isinstance(cfg,dict):self.config=cfg
        except (OSError,ValueError):pass
        self.reader=Reader() if not screen else None
        if self.reader:self.reader.select(self.config.get('device',''))
        self.cal=None
        self.tsc_status='Virtueel'
        self.s=s=max(55,min(96,(w.winfo_screenwidth()-212)//11,(w.winfo_screenheight()-285)//4))
        gap=round(s*.14)
        self.pitch=p=s+gap
        dh=p*4-gap+26
        dw=p*8-gap+26
        vw=round(dh*340/452)
        width=dw+vw+52
        header=tk.Frame(w,bg=BG,width=width,height=88)
        header.grid(row=0,column=0,columnspan=2)
        header.grid_propagate(False)
        def label(parent,text,x,y,size,color=WHITE,weight='Segoe UI Semibold',right=False):
            element=tk.Label(parent,text=text,fg=color,bg=BG,font=(weight,-size),bd=0,padx=0)
            element.place(x=x,y=y,anchor='e' if right else 'w')
            return element
        label(header,'RAIL',18,30,26,WHITE,'Segoe UI Black')
        label(header,'DECK',81,30,26,CYAN,'Segoe UI Black')
        self.type=label(header,'',166,31,16,GOLD)
        self.train=label(header,'',18,62,18 if s>72 else 15,WHITE)
        self.live=label(header,'',width-18,62,13,MUTED,right=True)
        self.navigation={}
        links=[('Zoeken',self.find),('Boekje',self.booklet),('Taal',lambda:self.go('lang')),('Menu',lambda:self.go('menu')),
               ('Treinen',lambda:self.go('fleet')),('Demo',self.restart),('Auto TSW',self.connect)]
        step=min(94,(width-244)//len(links))
        for i,(name,fn) in enumerate(links):
            b=tk.Button(header,text=name,command=fn,bg='#11304a',fg=WHITE,relief='flat',
                        activebackground=CYAN,activeforeground=BG,bd=0,cursor='hand2',font=('Segoe UI Semibold',-14))
            self.navigation[name]=b
            b.place(x=width-18-step*(len(links)-i),y=14,width=step-6,height=33)
        self.header_language()
        self.canvas=c=tk.Canvas(w,width=dw,height=dh,bg='#0c2032',highlightthickness=0)
        c.grid(row=1,column=0,padx=(18,16))
        self.items=[]
        for i in range(32):
            x,y=13+p*(i%8),13+p*(i//8)
            c.create_rectangle(x-4,y-4,x+s+3,y+s+3,outline='#030812',width=4)
            self.items.append(c.create_image(x,y,anchor='nw'))
        self.panel_size=(vw,dh)
        self.preview=tk.Label(w,bd=0,highlightthickness=0,bg=BG)
        self.preview_token=None
        self.v=Virtual(w,vw,dh,self.desk.axis,self.desk.switch,self.configure)
        self.v.canvas.grid(row=1,column=1,padx=(0,18))
        footer=tk.Frame(w,width=width,height=82,bg=BG)
        footer.grid(row=2,column=0,columnspan=2)
        self.line=label(footer,'',18,23,15,CYAN)
        self.speed=label(footer,'',width-18,23,16,GOLD,right=True)
        self.hint=label(footer,'',18,52,14 if s>=74 else 12,MUTED,'Segoe UI')
        c.bind('<ButtonPress-1>',self.click)
        c.bind('<ButtonRelease-1>',self.release)
        c.bind('<Motion>',self.hover)
        c.bind('<Leave>',lambda _:setattr(self,'cursor',None))
        w.bind('<Escape>',lambda e:self.go('menu'))
        w.bind('<Control-f>',self.find)
        self.thread=None
        if not screen:
            self.thread=threading.Thread(target=deck_io,args=(self,),daemon=True)
            self.thread.start()
        self.draw(time.monotonic())
        logging.info('RailDeck gereed • %s', 'Auto' if auto else 'Demo')

    def go(self,page):
        self.desk.goto(page)
        self.lastdraw=0

    def booklet(self):
        from booklet import export
        if not self.desk.d or self.desk.p is UNKNOWN:
            self.desk.notify(-1,'Geen rit')
            return
        try:
            path=export(self.desk,HOME/'Guides')
            os.startfile(str(path))
        except OSError:
            logging.exception('Boekje')
            self.desk.notify(-1,'Controleer')

    def find(self,event=None):
        from finder_window import FinderWindow
        if self.finder and self.finder.window.winfo_exists():
            return self.finder.focus()
        if not self.desk.d:
            self.desk.notify(-1,'Geen rit')
            self.lastdraw=0
            return 'break'
        self.finder=FinderWindow(self.win,self.desk,draw,self.show_key)
        return 'break'

    def show_key(self,item,generation):
        # A search result is a location, never a stored cab command.
        if not self.desk.d or generation!=self.desk.generation:return
        self.go(item.page)
        self.desk.sheet=getattr(item,'sheet',0)
        key=self.desk.keys()[item.index]
        if key.action!=item.key.action or key.label!=item.key.label:
            self.desk.notify(-1,'Nogmaals')
            return
        self.highlight=(item,generation,time.monotonic()+6.)
        self.priority=(item.index,)

    @staticmethod
    @lru_cache(32)
    def highlight_image(*args):
        from finder_window import outlined
        return outlined(draw(*args))

    def header_language(self):
        for name,b in self.navigation.items():
            text=tr(name)
            b.configure(text=text,font=(ui_family(text,'Segoe UI Semibold'),-14))

    def change_language(self,lang):
        self.desk.language_request=None
        self.desk.drop_inputs()
        try:set_language(lang,save=True)
        except OSError:
            set_language(lang)
            logging.warning('Cannot save language setting')
        draw.cache_clear()
        self.highlight_image.cache_clear()
        clear_cache()
        self.header_language()
        self.v.canvas.destroy()
        self.v=Virtual(self.win,*self.panel_size,self.desk.axis,self.desk.switch,self.configure)
        self.v.canvas.grid(row=1,column=1,padx=(0,18))
        self.laststatus=None
        self.prev=[None]*32
        self.go('menu')

    def restart(self):
        self.desk.practice(self.desk.pick)
        self.lastdraw=0

    def connect(self):
        self.desk.auto()
        self.lastdraw=0

    def save(self,cfg):
        tmp=self.config_path.with_suffix('.tmp')
        tmp.write_text(json.dumps(cfg,indent=2),'utf8')
        tmp.replace(self.config_path)
        self.config=cfg
        self.reader.select(cfg.get('device',''))
        self.desk.panel.detach()

    def configure(self):
        if not self.reader:
            self.desk.notify(-1,'Schermmodus')
            return
        if self.cal and self.cal.exists():return
        self.desk.panel.detach()
        self.cal=Calibration(self.win,self.reader,self.config,self.save)

    def at(self,x,y):
        col,dx=divmod(x-13,self.pitch)
        row,dy=divmod(y-13,self.pitch)
        return row*8+col if 0<=col<8 and 0<=row<4 and dx<self.s and dy<self.s else None

    def hover(self,e):
        i=self.at(e.x,e.y)
        if i!=self.cursor:
            self.cursor=i
            self.canvas.configure(cursor='hand2' if i is not None else '')

    def preview_train(self):
        # Never change the active demo, cab or hardware bindings on hover.
        key=self.display[self.cursor] if self.desk.page=='fleet' and self.cursor is not None else None
        name=key.action[1] if key and key.icon.startswith('fleet:') else None
        token=(name,get_language()) if name else None
        if token==self.preview_token:return
        self.preview_token=token
        if not name:
            self.preview.grid_forget()
            return
        from train_art import card
        self.preview.image=ImageTk.PhotoImage(card(name,*self.panel_size))
        self.preview.configure(image=self.preview.image)
        self.preview.grid(row=1,column=1,padx=(0,18))
        self.preview.lift()

    def touch(self,i):
        if self.display and self.drawn_mode==(self.desk.page,self.desk.generation):
            if getattr(self,'drawn_sheet',0)!=getattr(self.desk,'sheet',0):return
            self.desk.down(i,self.display[i].action)
            self.priority=(i,)
            self.lastdraw=0

    def click(self,e):
        i=self.at(e.x,e.y)
        if i is not None:
            self.mouse=i
            self.touch(i)

    def release(self,e):
        if self.mouse is not None and self.mouse not in self.pressed:self.desk.up(self.mouse)
        self.mouse=None
        self.lastdraw=0

    def update_status(self,now):
        desk=self.desk
        d=desk.d
        demo=bool(desk.demo)
        mode='DEMO' if demo else 'AUTO'
        p=desk.p
        title=p['name'] if d else 'Kies een rit in TSW 7'
        if desk.page=='fleet':title='Trein kiezen    /    Start een nieuwe demo'
        xl='XL verbonden' if self.linked else 'Virtueel XL'
        status=f'{tr(xl)}    •    TSC-X  {tr(self.tsc_status)}'
        kmh=speed_kmh(d)
        speed=f"{kmh:.1f} km/h" if kmh is not None else '– km/h'
        distance=f"{d.get('km',0):.2f} km    /    " if demo else ''
        signal='Gepauzeerd' if d.get('paused') else 'Ingreep' if d.get('atbstop') else 'Deuren open' if d.get('doors') else ''
        if d.get('warning'):signal='Bevestig de waarschuwing'
        if not demo and not d:signal='Verbinden' if desk.sim.status=='Koppelen' else desk.sim.status
        if desk.until>now:signal=desk.tip
        page_hint=self.display[31].detail if self.display and self.display[31].action[:1]==('sheet',) else ''
        info=tr(PAGES[desk.page])+' '+page_hint+'     '+tr(signal)
        if self.cursor is not None and self.cursor<len(self.display):
            key=self.display[self.cursor]
            if key.action and key.action[0]=='pick':info=tr(key.action[1])
        note={
            'fleet':'Kies bovenaan een land en klik op een trein. De demo start rijklaar. Auto TSW volgt het spel.',
            'menu':'Sleep de hendels rechts of houd Tractie + ingedrukt. Via Treinen wissel je van demo.',
            'rijden':tr('Tractie')+'  /  '+tr('Rem')+'     ·     '+tr('Vorige')+'  /  '+tr('Volgende'),
            'licht':'De extra lichtknoppen verschillen per cabine. In Auto verschijnen ze zodra TSW ze bevestigt.',
            'safety':'In de demo oefen je met een vereenvoudigde beveiliging. Bij ingreep eerst stilstaan en vrijgeven.',
            'standen':'Druk op een stand voor de gewenste tractie of remkracht.',
            'opstart':('Gebruik Basis aan bij stilstand om de oefentrein opnieuw in te stellen.' if p['icm'] else
                       'De oefentrein staat al klaar. Gebruik Rijklaar om bij stilstand de basisinstellingen terug te zetten.')
        }.get(desk.page,'Menu of Esc brengt je terug. De demo bedient alleen de oefentrein.')
        if not demo and desk.page!='fleet':
            note=('Gebruik de fysieke bediening met TSW op de voorgrond. De virtuele hendels volgen het spel.'
                  if d else desk.connection_hint())
            if d and p is UNKNOWN:note='Onbekend type. Basisbediening via standaardtoetsen. Controleer de indeling in TSW.'
        if desk.page=='menu' and d and p is not UNKNOWN:note=HINT
        if desk.page=='lang':note='Kies een taal op het deck. RailDeck onthoudt je keuze.'
        if desk.page.startswith('pis'):
            note=('Kies een stel, druk op Wijzigen en selecteer via A – Z en Stations de bestemming.' if demo
                  else 'Open het vergrote linkerscherm in de SNG. Kies een stel, Wijzigen, een letter en daarna het station.')
            if desk.page=='pis_results' and not demo:
                note='Controleer de keuze op de SNG. De vakken tellen per rij van links naar rechts.'
        values=(tr(mode),tr(title),status,info,distance+speed,tr(note))
        if values!=self.laststatus:
            for n,(label,value) in enumerate(zip((self.type,self.train,self.live,self.line,self.speed,self.hint),values)):
                if self.laststatus and self.laststatus[n]==value:continue
                size=18 if label==self.train else 16 if label in (self.type,self.speed) else 15 if label==self.line else 13
                label.configure(text=value,font=(ui_family(value,'Segoe UI Semibold'),-size))
            if not self.laststatus or self.laststatus[0]!=values[0]:
                self.type.configure(fg=GOLD if demo else CYAN)
            self.laststatus=values

    def draw(self,now):
        desk=self.desk
        self.display=keys=desk.keys()
        self.drawn_mode=(desk.page,desk.generation)
        self.drawn_sheet=getattr(desk,'sheet',0)
        minimized=self.win.state()=='iconic'
        mark=-1
        if getattr(self,'highlight',None):
            item,generation,until=self.highlight
            if (self.drawn_mode==(item.page,generation) and self.drawn_sheet==getattr(item,'sheet',0) and now<until
                    and item.index not in desk.held and keys[item.index].action==item.key.action
                    and keys[item.index].label==item.key.label):
                mark=item.index
            else:self.highlight=None
        fresh=[]
        for i,k in enumerate(keys):
            if i in desk.alerts:
                msg,until=desk.alerts[i]
                if until>now:k=Key(msg,'','orange')
            press=i in desk.held or i==self.mouse
            art=k.display_artwork(press)
            im=self.highlight_image(*art) if i==mark else draw(*art)
            fresh.append(im)
            if minimized or self.prev[i] is im:continue
            pic=im if self.s==96 else im.resize((self.s,self.s))
            if self.images[i] is None:
                self.images[i]=ImageTk.PhotoImage(pic)
                self.canvas.itemconfigure(self.items[i],image=self.images[i])
            else:self.images[i].paste(pic)
            self.prev[i]=im
        self.frames=DeckFrame(fresh,desk.generation,keys)
        if not minimized:
            self.v.show({**desk.shadow,**feedback(desk)},desk.pressed,bool(desk.demo),desk.panel.armed)
            if hasattr(self,'preview'):self.preview_train()
            self.update_status(now)
        self.lastdraw=now

    def finish(self):
        self.stop.set()
        self.win.quit()

    def frame(self):
        now=time.monotonic()
        desk=self.desk
        if now>=self.lastcheck:
            self.lastcheck=now+.65
            for name in ('demo','auto','show'):
                flag=HOME/('open-'+name)
                if flag.exists():
                    flag.unlink(missing_ok=True)
                    if name=='demo' and not desk.demo:self.restart()
                    if name=='auto':self.connect()
                    self.win.deiconify()
                    self.win.lift()
        # Pick up a new cab before handling events, then drain queued key-up
        # events before deciding whether a held key needs another step.
        desk.tick(now,repeat=False)
        if getattr(self,'finder',None):
            if not self.finder.window.winfo_exists():
                self.finder=None
            elif desk.generation!=self.finder.generation:
                self.finder.close()
                self.finder=None
        while not self.events.empty():
            visible,held=self.events.get()
            for i in self.pressed-held:
                if i!=self.mouse:desk.up(i)
            for i in sorted(held-self.pressed):
                if (self.display and isinstance(visible,dict)
                        and visible.get(i)==(desk.generation,self.display[i].action)):
                    self.touch(i)
            self.pressed=held
            self.lastdraw=0
        desk.repeat_keys(now)
        if desk.quit:
            self.finish()
            return
        if desk.language_request:self.change_language(desk.language_request)
        if desk.configure:
            desk.configure=False
            self.configure()
        if self.reader and not (self.cal and self.cal.exists()):
            state=self.reader.read()
            self.tsc_status=('Virtueel' if not state else 'Verbonden' if self.config.get('enabled') else 'Kalibreer')
            focused=True
            if state and not desk.demo and self.config.get('enabled'):
                from windows_io import active_game
                focused=active_game()
            desk.panel.sample(state,self.config,now,focused)
        if now-self.lastdraw>.052:self.draw(now)
        self.win.after(13,self.frame)

    def run(self):
        def error(*args):
            logging.error('RailDeck',exc_info=args)
            self.finish()
        self.win.report_callback_exception=error
        try:
            self.frame()
            self.win.mainloop()
        finally:
            self.stop.set()
            if self.thread:self.thread.join(2)
            self.desk.close()
            self.win.destroy()
            logging.info('RailDeck gesloten')

def self_test():
    """Check a packaged copy without acquiring USB, sending input or writing settings."""
    import device, simulator, controller, finder, finder_window, booklet
    from i18n import LANGUAGES
    from PIL import features
    if not features.check('jpg') or not (ROOT/'RailDeck.ico').is_file():return 2
    if len(CATALOG)!=46 or not tk.Tcl().eval('info patchlevel'):return 3
    desk=Desk()
    try:
        desk.practice(CATALOG[1])
        for language in LANGUAGES:
            set_language(language)
            if not booklet.maps(desk.p,desk.d):return 7
            choices=finder.search(finder.entries(desk.p,desk.d,'Demo'),'ATB')
            if not choices or any(not item.key.action for item in choices):return 6
            for page,index in [('menu',13),('sng',19),('pis',11),('lang',14),('rijden',31),('fleet',18)]:
                desk.goto(page)
                keys=desk.keys()
                if len(keys)!=32:return 4
                key=keys[index]
                im=render(tr(key.label),key.icon,key.tone,tr(key.detail),key.active,navigation=key.navigation)
                if page=='rijden':im=finder_window.outlined(im)
                if im.size!=(96,96) or not device._jpeg(im.tobytes()):return 5
    finally:desk.close()
    return 0

def main():
    if '--self-test' in sys.argv:raise SystemExit(self_test())
    set_language(initial_language())
    HOME.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s',handlers=[
        RotatingFileHandler(HOME/'raildeck.log',maxBytes=125000,backupCount=1,encoding='utf-8')])
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateMutexW.restype=ctypes.c_void_p
    lock=kernel.CreateMutexW(None,False,'Local\\RailDeckMultiTSW7')
    if not lock:raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error()==183:
        mode='auto' if '--auto' in sys.argv else 'demo' if '--demo' in sys.argv else 'show'
        (HOME/('open-'+mode)).touch()
        return
    try:App('--auto' in sys.argv,'--screen' in sys.argv).run()
    except Exception:
        logging.exception('Opstartfout')
        ctypes.windll.user32.MessageBoxW(None,tr('Controleer raildeck.log in')+' '+str(HOME),'RailDeck',16)

if __name__=='__main__':main()
