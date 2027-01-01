"""Keyboard and mouse navigation to a cab key. This view cannot send commands."""
import tkinter as tk
from PIL import ImageTk, ImageDraw
from i18n import tr
from keyart import ui_family
import finder

BG, PANEL, TEXT, MUTED, CYAN = '#071523','#102942','#f0f7ff','#adbed0','#4ee6f3'


def outlined(tile):
    """Accent only the requested key, preserving its original colour and symbols."""
    result=tile.copy()
    ink=ImageDraw.Draw(result)
    ink.rounded_rectangle((1,1,94,94),radius=11,outline='#04101e',width=5)
    ink.rounded_rectangle((1,1,94,94),radius=11,outline=CYAN,width=3)
    return result


class FinderWindow:
    def __init__(self,parent,desk,render,choose):
        self.choose=choose
        self.render=render
        self.generation=desk.generation
        self.items=finder.entries(desk.p,desk.d,desk.sim.status if desk.sim else 'Demo',desk.level)
        if hasattr(desk,'sheets'):
            from xl_panel import locations
            self.items=locations(desk,self.items)
        plus={e.label for e in self.items if e.key.icon in ('plus','brake+')}
        minus={e.label for e in self.items if e.key.icon in ('minus','brake-')}
        self.pairs=plus & minus
        self.window=w=tk.Toplevel(parent)
        w.withdraw()
        w.title('RailDeck    •    '+tr('Knop zoeken'))
        w.resizable(False,False)
        w.transient(parent)
        w.configure(bg=BG)
        w.protocol('WM_DELETE_WINDOW',self.close)
        w.bind('<Escape>',self.close)
        w.bind('<Return>',self.select)
        w.bind('<KP_Enter>',self.select)
        w.bind('<Control-f>',self.focus)
        height=min(464,max(408,w.winfo_screenheight()-100))
        width=670
        x=parent.winfo_rootx()+(parent.winfo_width()-width)//2
        y=parent.winfo_rooty()+(parent.winfo_height()-height)//2
        w.geometry(f'{width}x{height}+{max(0,x)}+{max(32,y)}')
        font=(ui_family(),-15)
        bold=ui_family(default='Segoe UI Semibold')
        def label(text,x,y,size,color=TEXT,anchor='w'):
            control=tk.Label(w,text=text,fg=color,bg=BG,bd=0,padx=0,pady=0,font=(bold,-size))
            control.place(x=x,y=y,anchor=anchor)
            return control
        label(tr('Knop zoeken'),20,27,19)
        label(tr(desk.p['name']) if desk.d else 'RailDeck',width-20,27,15,CYAN,'e')
        self.term=tk.StringVar(w)
        self.prompt=tk.Entry(w,textvariable=self.term,font=(bold,-17),fg=TEXT,bg=PANEL,
                             insertbackground=CYAN,relief='flat',bd=7,highlightthickness=1,
                             highlightcolor=CYAN,highlightbackground=PANEL)
        self.prompt.place(x=20,y=52,width=390,height=39)
        self.prompt.bind('<Down>',lambda e:self.shift(1))
        self.prompt.bind('<Up>',lambda e:self.shift(-1))
        self.counter=label('',430,71,14,MUTED)
        self.rows=tk.Listbox(w,exportselection=False,font=font,selectmode=tk.BROWSE,bg=PANEL,
                             fg=TEXT,bd=6,relief='flat',highlightthickness=0,activestyle='none',
                             selectforeground=BG,selectbackground=CYAN)
        self.rows.place(x=20,y=101,width=373,height=height-155)
        scroll=tk.Scrollbar(w,orient='vertical',command=self.rows.yview)
        scroll.place(x=393,y=101,width=17,height=height-155)
        self.rows.configure(yscrollcommand=scroll.set)
        self.rows.bind('<<ListboxSelect>>',self.preview)
        self.rows.bind('<Double-Button-1>',self.select)
        self.tile=label('',540,143,12,anchor='center')
        self.where=label('',540,210,14,TEXT,'center')
        self.map=tk.Canvas(w,bg=BG,highlightthickness=0,width=160,height=80)
        self.map.place(x=460,y=226)
        self.dots=[]
        for i in range(32):
            left=20*(i%8)+2
            top=20*(i//8)+2
            self.dots.append(self.map.create_rectangle(left,top,left+15,top+15,outline='',fill=PANEL))
        self.go=tk.Button(w,text=tr('Toon knop')+'   ↵',font=(bold,-15),bd=0,bg=CYAN,fg=BG,
                          activebackground=TEXT,activeforeground=BG,relief='flat',command=self.select,
                          cursor='hand2')
        self.go.place(x=438,y=height-94,width=204,height=40)
        label(tr('De knop licht op zonder de bediening uit te voeren.'),20,height-26,13,MUTED)
        self.term.trace_add('write',self.refresh)
        self.refresh()
        w.deiconify()
        self.focus()

    def focus(self,event=None):
        self.window.lift()
        self.prompt.focus_set()
        self.prompt.selection_range(0,tk.END)
        return 'break'

    def close(self,event=None):
        self.window.destroy()
        return 'break'

    def refresh(self,*args):
        self.matches=finder.search(self.items,self.term.get())
        self.rows.delete(0,tk.END)
        for item in self.matches:
            sign={'plus':' +','brake+':' +','minus':' −','brake-':' −'}.get(item.key.icon,'')
            if item.label not in self.pairs or item.label.endswith(('+','−','–','-')):sign=''
            self.rows.insert(tk.END,f'{item.index+1:02d}   {item.page_label}   ·   {item.label}{sign}')
        self.counter.configure(text=f'{len(self.matches)} / {len(self.items)}' if self.matches else tr('Geen treffers'))
        self.go.configure(state=tk.NORMAL if self.matches else tk.DISABLED)
        if self.matches:self.rows.selection_set(0)
        self.preview()

    def shift(self,step):
        if self.matches:
            index=max(0,min(len(self.matches)-1,(self.rows.curselection() or (0,))[0]+step))
            self.rows.selection_clear(0,tk.END)
            self.rows.selection_set(index)
            self.rows.activate(index)
            self.rows.see(index)
            self.preview()
        return 'break'

    def current(self):
        indices=self.rows.curselection()
        if indices and indices[0]<len(self.matches):return self.matches[indices[0]]

    def preview(self,event=None):
        item=self.current()
        for i,dot in enumerate(self.dots):
            self.map.itemconfigure(dot,fill=CYAN if item and i==item.index else PANEL)
        if not item:
            self.tile.configure(image='')
            self.where.configure(text='')
            return
        k=item.key
        tile=self.render(tr(k.label),k.icon,k.tone,tr(k.detail),k.active,False,False,k.navigation)
        self.image=ImageTk.PhotoImage(tile,master=self.window)
        self.tile.configure(image=self.image)
        self.where.configure(text=f"{tr('Rij')} {item.index//8+1}    ·    {tr('Kolom')} {item.index%8+1}")

    def select(self,event=None):
        item=self.current()
        if item:
            self.close()
            self.choose(item,self.generation)
        return 'break'
