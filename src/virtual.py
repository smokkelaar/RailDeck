"""On-screen companion to the 32-key deck. Coordinates are local to the panel."""
import math
import tkinter as tk
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont, ImageTk

if __package__:
    from .keyart import ui_family, ui_font
    from .locale_tsc import tr
else:
    from keyart import ui_family, ui_font
    from locale_tsc import tr


_W, _H, _S = 340, 452, 2
_TOP, _BOTTOM = 99, 202
_NAVY, _CYAN, _GOLD, _RED = '#071523', '#4ee6f3', '#ffce42', '#fe6062'
_WHITE, _MUTED = '#f0f7ff', '#94abbe'
_AXES = (
    ('power', 'Tractie', 62, _CYAN),
    ('brake', 'Treinrem', 170, _GOLD),
    ('loco', 'Locrem', 278, '#ff9460'),
)
_KEYS = (
    ('ack', 'Bevestig', _GOLD), ('release', 'Vrij', _GOLD),
    ('override', 'Bevel', _GOLD), ('safety', 'Beveiliging', _GOLD),
    ('doors_l', 'Deur links', _CYAN), ('doors_r', 'Deur rechts', _CYAN),
    ('lights', 'Licht', _CYAN), ('wiper', 'Wisser', _CYAN),
    ('horn', 'Tyfoon', _WHITE), ('sand', 'Zand', _WHITE),
    ('emergency', 'NOODREM', _RED),
)
_BOUNDS = {name:(13+80*(n%4), 253+63*(n//4), 154 if n==10 else 74, 56)
           for n,(name,_,_) in enumerate(_KEYS)}
_BOUNDS['config'] = (216, 11, 111, 32)


@lru_cache(maxsize=24)
def _font(size):
    for path in ('bahnschrift.ttf','segoeuib.ttf','DejaVuSans-Bold.ttf'):
        try:
            font = ImageFont.truetype(path, size*_S)
            if path == 'bahnschrift.ttf':
                font.set_variation_by_axes([650,90])
            return font
        except (OSError,ValueError,AttributeError):
            continue
    return ImageFont.load_default(size=size*_S)


class _Art:
    """Draw once at double size, then resample for the available screen space."""
    def __init__(self,w,h,bg=None):
        self.image = Image.new('RGBA',(w*_S,h*_S),bg)
        self.d = ImageDraw.Draw(self.image)

    @staticmethod
    def coords(points):
        return tuple(round(v*_S) for v in points)

    def box(self,x,y,w,h,r,color,outline=None):
        self.d.rounded_rectangle(self.coords((x,y,x+w-.5,y+h-.5)),radius=r*_S,
                                 fill=color,outline=outline,width=_S)

    def line(self,color,*points,width=1):
        self.d.line(self.coords(points),fill=color,width=round(width*_S),joint='curve')

    def text(self,x,y,text,size,color,limit=200):
        # Keep the condensed panel face for Latin text. The common UI helper
        # selects the matching Japanese or simplified Chinese glyphs for CJK.
        use_ui = any(ord(ch) >= 0x3000 for ch in text)
        while True:
            font = ui_font(text, size*_S) if use_ui else _font(size)
            if size <= 9 or font.getlength(text) <= limit*_S:
                break
            size-=1
        x0,y0,x1,y1=font.getbbox(text)
        self.d.text((x*_S-(x0+x1)/2,y*_S-(y0+y1)/2),text,font=font,fill=color)

    def icon(self,role,x,y,c):
        def line(*pts,w=2):
            self.line(c,*(v+(x if i%2==0 else y) for i,v in enumerate(pts)),width=w)
        def ring(r):
            self.d.ellipse(self.coords((x-r,y-r,x+r,y+r)),outline=c,width=2*_S)
        def box(a,b,w,h,r=1):
            self.box(x+a,y+b,w,h,r,None,c)
        if role=='config':
            ring(6)
            ring(2)
            for n in range(8):
                a=n*math.pi/4
                line(math.cos(a)*5,math.sin(a)*5,math.cos(a)*8,math.sin(a)*8,w=2.5)
        elif role=='ack':
            line(-9,-1,-3,6,9,-7,w=3)
        elif role=='release':
            box(-7,-1,15,11,2)
            line(-5,-1,-5,-6,-2,-9,2,-9,5,-6,5,-4)
            line(0,2,0,6)
        elif role=='override':
            for a in (-8,1):line(a,-7,a+7,0,a,7,w=2.5)
        elif role=='safety':
            line(-8,-6,0,-9,8,-6,8,1,6,5,0,10,-6,5,-8,1,-8,-6)
            line(-4,0,-1,3,4,-3)
        elif role.startswith('doors_'):
            s=1 if role=='doors_l' else -1
            box(-1 if s==1 else -11,-9,12,19)
            line(5*s,-9,5*s,9,w=1.5)
            line(-4*s,0,-12*s,0)
            line(-8*s,-4,-12*s,0,-8*s,4)
        elif role=='lights':
            line(0,-8,5,-8,10,-4,10,4,5,8,0,8,0,-8)
            for j in (-6,0,6):line(-3,j,-11,j+2)
        elif role=='wiper':
            line(-11,-5,-6,-8,0,-9,6,-8,11,-5,6,8,-6,8,-11,-5)
            line(0,8,-3,-3,-7,-1,3,-6)
        elif role=='horn':
            line(-11,-3,-6,-3,2,-8,2,8,-6,3,-11,3,-11,-3)
            line(5,-4,7,0,5,4)
            line(8,-7,11,0,8,7)
        elif role=='sand':
            line(-9,-8,9,-8,3,-1,3,1,-3,1,-3,-1,-9,-8)
            for a,b in [(-3,4),(3,4),(0,7),(-6,8),(6,8)]:
                self.box(x+a-1,y+b-1,2.5,2.5,1,c)
        elif role=='emergency':
            ring(11)
            line(0,-7,0,2,w=3)
            line(0,4,0,7,w=3)


def _background(enabled):
    a=_Art(_W,_H,_NAVY)
    a.box(0,0,_W,_H,15,'#10273a','#38536a')
    a.box(2,2,_W-4,_H-4,14,'#0e2032')
    for x in (14,21,28):
        a.line(_CYAN,x,35,x+6,17,width=3.5)
    a.text(75,26,'TSC-X',25,_WHITE)
    led=_CYAN if enabled else _MUTED
    a.box(123,22,8,8,4,led)
    a.text(169,26,tr('ACTIEF' if enabled else 'KIJKEN'),12,led,68)
    a.line('#35516a',14,52,326,52)
    for _,title,x,color in _AXES:
        if not enabled:color=_MUTED
        a.box(x-49,60,98,184,9,'#061523','#294459')
        a.text(x,76,tr(title),15,_WHITE,90)
        a.box(x-10,88,20,126,8,'#203d52','#39546b')
        a.box(x-7,90,14,122,6,'#010914')
        for n in range(11):
            y=_BOTTOM-(_BOTTOM-_TOP)*n/10
            tick=11 if n%5==0 else 6
            c='#bdd4e5' if n%5==0 else '#527289'
            a.line(c,x-15-tick,y,x-15,y)
            a.line(c,x+15,y,x+15+tick,y)
        a.box(x-40,94,5,113,2,'#223b50')
        a.line(color,x+35,98,x+43,98,width=1.5)
        a.line(color,x+39,94,x+39,102,width=1.5)
        a.line(color,x+35,202,x+43,202,width=1.5)
    return a.image


def _grip(color):
    a=_Art(68,31)
    a.box(2,4,64,27,6,'#000814')
    a.box(1,1,66,26,6,'#0c1826','#8598aa')
    a.box(3,3,62,20,4,'#405369')
    a.box(4,4,60,8,3,'#596d82')
    a.line('#96a8b8',8,4,59,4)
    for y in (8,18):
        for x in range(12,58,4):
            a.line('#1e3042',x,y-1,x,y+2,width=2)
    a.box(4,11,60,4,1,color)
    return a.image


def _button(name,title,color,state):
    title=tr(title)
    _,_,w,h=_BOUNDS[name]
    a=_Art(w,h)
    down=state=='down'
    red=name=='emergency'
    muted=state=='muted'
    edge=color if state in ('hover','down') else '#c54852' if red else '#476178'
    bg=('#fc696b' if red else color) if down else '#661d2b' if red else '#20394f'
    fg=_NAVY if down else _MUTED if muted else _WHITE
    ink=_NAVY if down else _MUTED if muted else _WHITE if red else color
    if muted:bg,edge='#172837','#2b4256'
    a.box(0,2,w,h-2,7,'#040c16')
    offset=2 if down else 0
    a.box(0,offset,w,h-3,7,bg,edge)
    if not down:
        a.line('#8d3942' if red and not muted else '#39546c',6,2,w-6,2)
    if name=='config':
        a.icon(name,17,14+offset,ink)
        a.text(66,14+offset,title,14,fg,74)
    elif red:
        a.icon(name,23,26+offset,ink)
        a.text(93,26+offset,title,18,fg,105)
    else:
        a.icon(name,w/2,17+offset,ink)
        a.text(w/2,40+offset,title,14,fg,w-6)
    return a.image


class Virtual:
    """Three absolute controls and eleven independent press/release buttons."""
    def __init__(self,parent,width,height,on_axis,on_button,on_config):
        self.sx=width/_W
        self.sy=height/_H
        self.on_axis=on_axis
        self.on_button=on_button
        self.on_config=on_config
        self.canvas=c=tk.Canvas(parent,width=width,height=height,bg=_NAVY,
                                highlightthickness=0,bd=0,takefocus=0)
        self.enabled=True
        self._pressed=set()
        self._down=self._drag=self._hover=None
        self._axis={}
        self._parts={}
        self._buttons={}
        self._assets={}
        self._frames={v:self._photo(_background(v)) for v in (False,True)}
        self._base=c.create_image(0,0,image=self._frames[True],anchor='nw')
        for role,_,x,color in _AXES:
            self._assets[role]={v:self._photo(_grip(color if v else _MUTED))
                                for v in (True,False)}
            bar=c.create_rectangle(0,0,0,0,fill=color,outline='')
            grip=c.create_image(0,0,image=self._assets[role][True],anchor='nw')
            value=c.create_text(x*self.sx,228*self.sy,fill=color,
                                font=(ui_family(),-round(17*min(self.sx,self.sy)),'bold'))
            self._parts[role]=(x,bar,grip,value)
        for name,title,color in (*_KEYS,('config','Kalibreer',_CYAN)):
            self._assets[name]={state:self._photo(_button(name,title,color,state))
                                for state in ('up','hover','down','muted')}
            x,y,_,_=_BOUNDS[name]
            self._buttons[name]=c.create_image(x*self.sx,y*self.sy,anchor='nw',
                                             image=self._assets[name]['up'])
        c.bind('<ButtonPress-1>',self._start)
        c.bind('<B1-Motion>',self._move)
        c.bind('<ButtonRelease-1>',self._end)
        c.bind('<Motion>',self._motion)
        c.bind('<Leave>',lambda _:self._highlight(None))
        c.bind('<Unmap>',lambda _:self._end())
        self.show({},set())

    def _photo(self,img):
        size=(round(img.width*self.sx/_S),round(img.height*self.sy/_S))
        return ImageTk.PhotoImage(img.resize(size,Image.Resampling.LANCZOS),master=self.canvas)

    def _draw_axis(self,role,fraction):
        v=max(0.,min(1.,float(fraction)))
        if self._axis.get(role)==v:return
        self._axis[role]=v
        x,bar,grip,value=self._parts[role]
        y=_BOTTOM-(_BOTTOM-_TOP)*v
        c=self.canvas
        c.coords(bar,(x-40)*self.sx,y*self.sy,(x-35)*self.sx,_BOTTOM*self.sy)
        c.coords(grip,(x-34)*self.sx,(y-13)*self.sy)
        c.itemconfigure(value,text=f'{v:.0%}')

    def _draw_key(self,name):
        if name not in self._buttons:return
        state=('muted' if not self.enabled and name!='config' else
               'down' if name==self._down or name in self._pressed else
               'hover' if name==self._hover else 'up')
        self.canvas.itemconfigure(self._buttons[name],image=self._assets[name][state])

    def show(self,axes,pressed,enabled=True,locked=()):
        """Display external state without feeding it back into the callbacks."""
        self.locked=frozenset(locked)
        if self._drag in self.locked:self._drag=None
        changed=set(pressed)^self._pressed
        self._pressed=set(pressed)
        if self.enabled!=enabled:
            self.enabled=enabled
            self._drag=self._down=self._hover=None
            self.canvas.configure(cursor='')
            self.canvas.itemconfigure(self._base,image=self._frames[enabled])
            for name,_,_,color in _AXES:
                _,bar,grip,value=self._parts[name]
                self.canvas.itemconfigure(grip,image=self._assets[name][enabled])
                for item in (bar,value):
                    self.canvas.itemconfigure(item,fill=color if enabled else _MUTED)
            changed=set(self._buttons)
        for role in self._parts:
            if role!=self._drag:self._draw_axis(role,axes.get(role,0))
        for name in changed:self._draw_key(name)

    def _hit(self,event):
        x,y=event.x/self.sx,event.y/self.sy
        for name,(u,v,w,h) in _BOUNDS.items():
            if u<=x<u+w and v<=y<v+h:
                return name if self.enabled or name=='config' else None
        if self.enabled and _TOP-13<=y<=_BOTTOM+13:
            for role,_,cx,_ in _AXES:
                if abs(cx-x)<=46 and role not in getattr(self,'locked',()):return role
        return None

    def _highlight(self,name):
        if self._hover==name:return
        old,self._hover=self._hover,name
        self._draw_key(old)
        self._draw_key(name)
        self.canvas.configure(cursor='sb_v_double_arrow' if name in self._parts else
                              'hand2' if name else '')

    def _motion(self,event):
        self._highlight(self._hit(event))

    def _start(self,event):
        name=self._hit(event)
        if name is None:return
        if name in self._parts:
            self._drag=name
            handle=_BOTTOM-self._axis[name]*(_BOTTOM-_TOP)
            delta=event.y/self.sy-handle
            self._offset=delta if abs(delta)<=12 else 0
            self._move(event)
        else:
            self._down=name
            self._draw_key(name)
            if name!='config':self.on_button(name,True)

    def _move(self,event):
        role=self._drag
        if role is None or not self.enabled:return
        v=(_BOTTOM-event.y/self.sy+self._offset)/(_BOTTOM-_TOP)
        v=round(max(0.,min(1.,v)),3)
        if v!=self._axis[role]:
            self._draw_axis(role,v)
            self.on_axis(role,v)

    def _end(self,event=None):
        name=self._down
        self._drag=self._down=None
        if name is None:return
        self._draw_key(name)
        if name=='config':
            if event is not None and self._hit(event)==name:self.on_config()
        elif self.enabled:self.on_button(name,False)
