"""Batch print all XL reference guides on Windows. Requires reportlab and test deps."""
import sys
import argparse
from pathlib import Path
from unittest.mock import Mock, patch
from functools import lru_cache
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
from tests.test_live_pages import confirmed
from profiles import CATALOG
from io import BytesIO
from reportlab.lib.utils import ImageReader
from reportlab import rl_config
from booklet import key_png
from booklet import maps, notes, caption, coord
from briefing import print_steps
from story_keys import instructions, tiles, legend
from cab import PAGES
from demo import Demo
from i18n import LANGUAGES, set_language, tr
import simulator

W,H=A4
navy='#102D4C'
teal='#00635E'
gray='#44596A'

@lru_cache(maxsize=900)
def picture(data):
    return ImageReader(BytesIO(data))

def sample(p):
    with patch.object(simulator,'key_path',return_value=Mock(read_text=lambda **kw:'')):
        client=simulator.Sim()
    try:
        return confirmed(client,p,p['aliases'][0],'F')[0]
    finally:client.close()

@lru_cache(maxsize=30000)
def width(text,font,size):
    return fonts.stringWidth(text,font,size)

def generate(p,live,lang,folder):
    set_language(lang)
    slug=(p['tag']+'-'+p['short']).replace('/','-').replace(' ','-')
    path=folder/f'{slug}-{lang}.pdf'
    c=Canvas(str(path),pagesize=A4,pageCompression=1)
    c.setTitle('RailDeck / '+p['name']+' / '+lang)
    c.setAuthor('RailDeck')
    normal={'ja':'JP','zh':'CN'}.get(lang,'Body')
    def text(x,y,s,size=10,color=navy,limit=510,bold=False,center=False):
        font='Bold' if bold and normal=='Body' else normal
        if any(ord(ch)>0x3000 for ch in s) and normal=='Body':font='CN'
        factor=min(1,limit/max(1,width(s,font,size)))
        c.setFont(font,size*factor)
        c.setFillColor(color)
        (c.drawCentredString if center else c.drawString)(x,y,s)
    def header(mode):
        text(32,799,'RailDeck   /   '+p['name'],14,navy,425,True)
        text(466,799,mode+'   ·   '+lang.upper(),11,teal,98,True)
        c.setLineWidth(1.3)
        c.setStrokeColor(teal)
        c.line(32,787,563,787)
        text(32,25,'RailDeck    /    Stream Deck XL    /    '+p['short'],9,gray)
        text(538,25,str(c.getPageNumber()),10,teal)
    header('XL')
    text(32,737,tr('Startgids'),26,navy,370,True)
    text(445,737,p['tag']+'   '+p['short'],13,teal,115)
    y=697
    for note in notes():
        lines=simpleSplit(note,normal,11,490) if lang not in ('ja','zh') else [note[i:i+43] for i in range(0,len(note),43)]
        for line in lines:
            text(34,y,line,11,gray)
            y-=16
        y-=9
    y=min(470,y-8)
    text(32,y,tr('Startvolgorde'),15,teal,350,True)
    for num,(name,dest) in enumerate(print_steps(p),1):
        y-=27
        text(32,y,f'{num:02}',11,teal)
        text(74,y,tr(name),11,navy,260,True)
        text(362,y,tr(PAGES[dest]),11,gray,185)
    text(32,54,'github.com/smokkelaar/RailDeck',10,teal)
    c.showPage()
    demo=Demo(p).snapshot
    paths={}
    live_maps=maps(p,live,paths=paths)
    title,groups=instructions(p,live,paths)
    def wrap(value,size):
        if lang not in ('ja','zh'):return simpleSplit(value,normal,size,522)
        count=int(510/size)
        return [value[i:i+count] for i in range(0,len(value),count)]
    def story_page():
        header('TSW 7')
        text(32,752,title,19,navy,530,True)
        y=730
        for line in wrap(legend(),10):
            text(32,y,line,10,gray,530)
            y-=14
        return y-12
    y=story_page()
    for heading,blocks in groups:
        for index,(paragraph,rows) in enumerate(blocks):
            lines=wrap(paragraph,11)
            height=len(lines)*15+len(rows)*91+12
            if y-height-(24 if not index else 0)<38:
                c.showPage()
                y=story_page()
                index=0
            if not index:
                text(32,y,heading,14,teal,530,True)
                y-=24
            for line in lines:
                text(32,y,line,11,navy,530)
                y-=15
            for row in rows:
                x=32
                for sep,i,key,hint in tiles(row):
                    if sep:text(x-5,y-25,sep,13,teal,15,True,True)
                    c.drawImage(picture(key_png(key)),x+8,y-51,49,49)
                    text(x+32,y-62,caption(key)[0],9,navy,66,True,True)
                    text(x+32,y-73,coord(i),9,teal,64,True,True)
                    if hint:text(x+32,y-83,hint,8,'#974014',70,True,True)
                    x+=76
                if row[2]:text(x+3,y-28,row[2],11,teal,555-x,True)
                y-=91
            y-=12
    c.showPage()
    for mode,data in [('TSW 7',live),('Demo',demo)]:
        sheets=live_maps if mode=='TSW 7' else maps(p,data)
        for n in range(0,len(sheets),2):
            header(mode)
            c.bookmarkPage(mode+str(n))
            c.addOutlineEntry(mode+'   /   '+sheets[n][0],mode+str(n))
            for j,(title,route,keys) in enumerate(sheets[n:n+2]):
                y=740-j*365
                text(32,y+20,title,15,navy,531,True)
                text(32,y,route,11,teal,531,True)
                for i,key in enumerate(keys):
                    x=32+(i%8)*66.7
                    top=y-8-(i//8)*74
                    text(x+31.5,top-6,coord(i),7,gray,63,False,True)
                    c.drawImage(picture(key_png(key)),x,top-72,63,63)
                    # Keep captions searchable without covering the device artwork.
                    label=' '.join(caption(key)).strip()
                    if label:
                        item=c.beginText(x,top-43)
                        item.setFont(normal,7)
                        item.setHorizScale(min(100,6100/max(1,width(label,normal,7))))
                        item.setTextRenderMode(3)
                        item.textOut(label)
                        item.setTextRenderMode(0)
                        c.drawText(item)
            c.showPage()
    c.save()

def main():
    rl_config.useA85=0
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--lang',choices=LANGUAGES)
    parser.add_argument('--train')
    args=parser.parse_args()
    for name,file in [('Body','segoeui.ttf'),('Bold','segoeuib.ttf'),('CN','msyh.ttc'),('JP','YuGothM.ttc')]:
        fonts.registerFont(TTFont(name,'C:/Windows/Fonts/'+file))
    for p in CATALOG:
        if args.train and p['short']!=args.train:continue
        d=sample(p)
        for lang in ([args.lang] if args.lang else LANGUAGES):
            folder=args.folder/lang
            folder.mkdir(exist_ok=True,parents=True)
            generate(p,d,lang,folder)
        print(p['short'],flush=True)

if __name__=='__main__':main()
