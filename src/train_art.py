"""Original XL cab portraits. Draw once at 4x resolution, also used for hover."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageColor
from profiles import BY_NAME

# Front shape, nose, body, window band and waist stripe.
RED='#ef302e'
WHITE='#f1f5f7'
YELLOW='#ffcc19'
BLUE='#1458a1'
SILVER='#c1ced7'
INK='#101b2c'
GLASS='#153449'
PURPLE='#78256b'
GREEN='#086252'
STEEL='#678094'
FACES={
    'ICMm 3':('kop',YELLOW,YELLOW,BLUE,BLUE),
    'SNG 3':('sprinter',YELLOW,WHITE,BLUE,YELLOW),
    'DB 766':('double',RED,RED,RED,WHITE),
    'BR 143':('east',RED,RED,RED,WHITE),
    'BR 146.2':('traxx',RED,RED,RED,WHITE),
    'BR 185.2':('cargo',RED,RED,RED,SILVER),
    'BR 363':('small',RED,RED,RED,WHITE),
    'ICE T':('tilt',WHITE,WHITE,INK,RED),
    'BR 442':('talent',RED,RED,INK,WHITE),
    'BR 294':('hood',RED,RED,RED,WHITE),
    'BR 185.5':('cargo','#343d49','#303b4b',INK,'#ec4830'),
    'ICE 3M':('bullet',WHITE,WHITE,INK,RED),
    'BR 111':('west',RED,RED,RED,WHITE),
    'BR 425':('slash',RED,RED,INK,WHITE),
    'ÖBB 1116':('taurus',RED,RED,RED,WHITE),
    'ÖBB 4024':('talent',RED,SILVER,RED,RED),
    'XC 220':('voyager',YELLOW,'#735870','#452d47','#ee4757'),
    '153 PRM':('single',YELLOW,WHITE,STEEL,RED),
    '153 Lite':('single',YELLOW,WHITE,STEEL,RED),
    'TfW 150/2':('gangway',YELLOW,WHITE,STEEL,RED),
    'LU 1972':('tube',RED,WHITE,WHITE,BLUE),
    '802 ×5':('hitachi',YELLOW,GREEN,GREEN,'#b4cfc1'),
    '802 ×9':('hitachi',YELLOW,GREEN,GREEN,'#b4cfc1'),
    'GWR 150/2':('gangway',YELLOW,GREEN,GREEN,'#c9d6c6'),
    'CTC-3':('coach',SILVER,SILVER,PURPLE,YELLOW),
    'HSP46':('hsp',PURPLE,SILVER,PURPLE,YELLOW),
    'CTC-5':('bilevel',SILVER,SILVER,PURPLE,YELLOW),
    'F40PH':('f40',SILVER,PURPLE,PURPLE,YELLOW),
    'ALP-46':('alp',SILVER,SILVER,STEEL,'#f77c32'),
    'Arrow III':('coach',SILVER,SILVER,STEEL,'#fa7633'),
    'ALP-45DP':('dual',SILVER,SILVER,STEEL,'#ed8033'),
    'NJT ML':('bilevel',SILVER,SILVER,STEEL,'#f98b29'),
    'AC4400':('wide',YELLOW,'#14396d',BLUE,YELLOW),
    'GP38-2':('gp',YELLOW,'#14396d',BLUE,YELLOW),
    'SD40-2':('sd',YELLOW,'#14396d',BLUE,YELLOW),
    'Rotem':('bilevel',WHITE,'#6ac3ed',BLUE,'#fdb943'),
    'Palm Cloud':('bilevel','#b1e6fc','#6ac3ed',WHITE,'#44a57a'),
    '766 TTC':('double',RED,RED,RED,WHITE),
    '146 TTC':('traxx',RED,RED,RED,WHITE),
    '323 TTC':('unit',YELLOW,'#c2c7d4','#596899','#e98c38'),
    '66 TTC':('shed',YELLOW,'#802c42','#802c42',YELLOW),
    '8F TTC':('steam','#252d39','#262e37',INK,RED),
    'SD40 TTC':('sd',YELLOW,'#255181',BLUE,YELLOW),
}

def shade(c,f):
    return tuple(min(255,round(v*f)) for v in ImageColor.getrgb(c))

@lru_cache(maxsize=48)
def portrait(name):
    p=BY_NAME[name]
    kind,face,body,band,stripe=FACES[p['short']]
    if p['tag']=='YN2':body,band='#7d94ae','#224a81'
    im=Image.new('RGB',(384,256))
    d=ImageDraw.Draw(im)
    def coords(xy):return tuple(round(4*x) for x in xy)
    def poly(c,*xy):d.polygon(coords(xy),fill=c)
    def line(c,w,*xy):d.line(coords(xy),fill=c,width=round(4*w),joint='curve')
    def box(c,x,y,r,b,rad=0):
        d.rounded_rectangle(coords((x,y,r,b)),radius=round(rad*4),fill=c)
    def dot(c,x,y,r):d.ellipse(coords((x-r,y-r,x+r,y+r)),fill=c)
    def lamp(x,y):
        dot(INK,x,y,2.4);dot('#fff4bb',x,y,1.55)
    for y in range(64):
        box(shade('#304f69',.48+y/95),0,y,96,y+1)
    poly('#172637',0,50,96,39,96,64,0,64)
    for x in (4,30):line('#7691a2',1.3,x,64,x+80,42)
    line('#090f1a',5,9,59,39,61,96,45)
    # Perspective side. The roof and sill converge towards the right.
    def side(c,x1,x2,y1,y2):
        def y(x,v):return v+(x-43)*(.33-.011*v)
        poly(c,x1,y(x1,y1),x2,y(x2,y1),x2,y(x2,y2),x1,y(x1,y2))
    side(INK,36,96,43,59)
    for x in (48,56,77,83,91):
        y=56-(x-43)*.24
        dot('#08111a',x,y,4.2);dot(STEEL,x,y,2.1);dot(INK,x,y,.95)
    tall=kind in ('double','bilevel')
    roof=5 if tall else 10
    hood=kind in ('sd','gp','wide','small','hood')
    if not hood and kind!='steam':
        side(shade(body,.69),37,96,roof,53)
        side(shade(body,1.18),37,96,roof,roof+2)
        side(shade(band,.74),38,96,19,33)
        side(stripe,39,96,38,41)
        side('#384e5d',37,96,51,54)
        if p['kind'] in ('cab','emu','dmu','metro') or tall:
            for x in (48,59,69,78,86,93):
                for top in ((12,33) if tall else (20,)):
                    side(INK,x,x+7,top,top+9)
                    side('#5493ae',x+.6,x+6,top+.7,top+3)
            side(stripe if kind not in ('kop','tube') else (BLUE if kind=='kop' else RED),57,66,15,51)
            side(GLASS,58,65,21,32)
            side(INK,61,62,16,51)
        else:
            side(shade(body,.44),49,59,16,51)
            side(shade(body,.8),50,58,17,50)
            side(GLASS,50,58,19,30)
            side('#84bccd',50,58,19,21)
            for x in range(64,96,3):
                side(shade(body,.44),x,x+1,17,31 if kind!='cargo' else 43)
            if kind=='cargo':side(WHITE,62,96,43,45)
    if p['kind']=='electric' or kind in ('kop','sprinter','talent','slash','bullet','tilt'):
        line('#97a9b5',1.5,50,11,77,17)
        line('#fa6343',1.5,65,13,57,7,70,2)
        line(SILVER,1.2,62,2,78,2)
    if kind=='steam':
        for x in (41,52,63,74,85):
            dot(INK,x,51-(x-41)*.18,7);dot(STEEL,x,51-(x-41)*.18,4.8)
            dot(INK,x,51-(x-41)*.18,3.8)
        side('#131e28',26,96,13,46)
        side('#405260',26,96,16,22)
        box('#101a24',31,5,39,19,1);box(INK,29,4,41,7,1)
        box('#25323e',51,9,60,21,4)
        side('#343f4e',76,95,4,44);side(INK,78,85,7,24)
        dot('#718292',26,33,20);dot('#111b26',26,33,19)
        dot('#323e4c',26,33,15);dot('#192431',26,33,14)
        line(SILVER,1,14,34,38,34);dot(STEEL,26,34,3)
        box(RED,3,49,47,56);line(SILVER,1.8,43,54,88,45)
        for x in (9,40):dot(INK,x,54,4)
        lamp(11,46)
        return im
    if hood:
        us=kind in ('sd','gp','wide')
        x=17 if kind=='gp' else 23
        side(shade(body,.82),x+20,96,17,48)
        side(stripe,x+20,96,42,45)
        for v in range(60,96,4):side(INK,v,v+2,20,36)
        side(INK,40,96,48,54)
        box(body,x,10,x+31,46,3)
        box(face,x,11,x+23,37,2)
        box(INK,x-2,9,x+33,13,1)
        for v in (x+1,x+12,x+24):
            box(INK,v,15,v+9,25,1);box('#578da1',v+1,16,v+7,19)
        w=34 if kind=='wide' else 21 if us else 24
        left=6 if kind=='wide' else 11
        poly(shade(body,.8),left+w,29,x+25,25,x+25,46,left+w,50)
        box(face,left,28,left+w,50,2)
        poly(shade(face,1.2),left,28,x,25,x+25,25,left+w,29)
        if kind=='small':
            box('#252b36',14,30,31,39,1)
            for y in range(31,39,2):line(STEEL,.7,15,y,30,y)
        if kind=='sd':line(YELLOW,1.2,46,31,54,31,54,46)
        if us:
            box(BLUE,left+3,36,left+w-3,39)
            for v in (33,29):lamp(left+w/2,v)
        else:box(WHITE,left,39,left+w,42)
        box(INK,3,47,44,58,1)
        line(stripe,1.6,4,50,4,36,11,36,11,48,36,48,36,36,44,36,44,50)
        for v in (9,38):lamp(v,47)
        for v in range(48,96,8):side(SILVER,v,v+1,35,48)
        side(SILVER,44,96,35,36)
    elif kind in ('bullet','tilt','hitachi','voyager','sprinter','taurus','talent','slash'):
        long=kind in ('bullet','hitachi','tilt')
        r=58 if long else 46
        tip=2 if long else 5
        poly(body,tip,46,tip+3,36,r-30,15,r-22,10,r-7,10,r,15,r+2,45,r-8,53,13,57,tip+2,52)
        poly(face,tip,46,tip+4,35,r-29,16,r-21,12,r-8,13,r-2,20,r-6,37,32,52,9,54)
        if kind in ('sprinter','talent','slash'):
            poly(INK,7,38,15,16,23,11,37,12,44,20,43,39,38,45,11,45)
        if kind=='hitachi':
            poly(GREEN,3,46,9,36,27,17,45,14,51,20,31,34,20,48,9,54)
            poly(YELLOW,5,43,20,29,37,31,31,44,19,51,7,50)
        if kind=='sprinter':
            poly(BLUE,41,20,50,18,53,35,41,48)
            poly(YELLOW,5,45,11,26,17,20,13,39,24,49,12,53)
        a=r-30
        poly(INK,a-9,30,a,15,a+6,13,r-9,14,r-3,19,r-3,29,r-13,33,a-5,33)
        poly('#38738e',a-6,28,a+2,17,r-11,17,r-7,23,r-15,29)
        poly('#85bbcd',a-5,27,a+2,17,a+11,17,a+1,27)
        if kind=='tilt':
            poly(WHITE,1,44,8,33,18,24,13,37,5,47)
            box(INK,32,14,39,16,1)
        if kind=='slash':
            line(WHITE,1.8,7,46,16,32,35,31,42,39)
        if kind in ('slash','talent','taurus','tilt'):line(INK,1.4,a+11,15,a+7,32)
        if kind in ('tilt','bullet'):
            line(RED,2.1,3,46,24,46,58,39)
            poly('#c4d2df',6,49,23,50,57,42,46,51,14,56)
        if kind in ('sprinter','talent','slash'):
            poly(face,8,47,21,35,31,35,43,46,37,52,13,55)
            box(INK,19,13,35,18,1);line('#ffbb35',1,21,15,32,15)
        for v in (10,34 if not long else 33):
            box(INK,v-4,38,v+5,43,2)
            line('#fffad0',1.9,v-2,40,v+3,40)
        box(INK,15,49,30,55,2)
    elif kind=='kop':
        box(YELLOW,6,16,45,55,5)
        poly(YELLOW,8,27,13,8,18,5,39,5,46,10,49,27)
        box(INK,12,10,43,22,3)
        box('#467e99',14,12,40,17,2)
        line(INK,1.5,27,11,27,22)
        box(BLUE,6,26,46,34)
        box('#d4940b',12,25,39,52,3)
        box(YELLOW,13,26,38,52,3)
        line('#e2a510',1,25,26,25,51)
        for v in (9,42):lamp(v,43)
        lamp(25,28)
        box(BLUE,9,51,43,56,2)
    else:
        radius=13 if kind=='tube' else 7 if kind in ('double','bilevel','unit') else 3
        box(face,5,roof,46,54,radius)
        if kind=='tube':box(RED,5,16,46,53,5)
        if kind in ('east','west','cargo','traxx','dual','alp','f40','hsp','shed'):
            box('#425768',9,roof-2,45,roof+4,2)
            if kind in ('traxx','cargo','alp','dual','hsp'):
                poly(INK,6,28,12,14,42,14,46,28,42,33,10,33)
            box(stripe,6,38,45,42)
            if kind in ('alp','dual'):box(BLUE,6,42,45,44)
            if kind=='east':box(WHITE,6,29,45,33)
            if kind=='cargo':box('#394553',6,46,45,52)
            if kind=='hsp':poly(YELLOW,5,35,25,43,46,35,46,39,25,47,5,39)
        if kind=='dual':
            poly(INK,6,25,11,14,40,14,46,25,46,37,6,37)
            line('#f4983a',1.8,6,35,26,39,46,35)
        if kind in ('bilevel','coach'):box(band,5,20,46,35)
        if kind=='double':box(INK,6,14,45,34,4)
        top=20 if kind in ('double','bilevel','unit','tube') else 17
        for v in (8,27):
            box(INK,v,top,v+16,31,2)
            poly('#48839e',v+2,top+1,v+15,top+1,v+10,top+6,v+1,top+6)
        if kind in ('gangway','coach','bilevel','unit','tube'):
            box(INK,17,13,34,53,2)
            box(face,19,15,32,51,1);box(GLASS,20,20,31,32,1)
        if kind in ('bilevel','double','unit','tube','single'):
            box(INK,15,roof+3,36,roof+8,1);line('#ffc14d',1.2,18,roof+5,32,roof+5)
        if kind in ('cargo','traxx','west','east','alp','dual','double'):lamp(25,12)
        for v in (11,40):lamp(v,45)
        box('#25394a',7,50,44,56,1)
        if kind in ('east','west','cargo','traxx','shed'):
            for v in (10,41):box(INK,v-4,49,v+5,54,1)
    box(INK,18,52,31,60,1)
    box(STEEL,21,53,28,56,1)
    return im



def card(name,width,height):
    """Larger cab view for the desktop train selector."""
    from keyart import ui_font
    from i18n import tr
    p=BY_NAME[name]
    out=Image.new('RGB',(width,height),'#0c2032')
    h=round(width*2/3)
    y=round(.13*height)
    out.paste(portrait(name).resize((width,h),Image.Resampling.LANCZOS),(0,y))
    pen=ImageDraw.Draw(out)
    def caption(text,x,cy,size,colour,anchor='lm',limit=.89):
        size=round(width*size)
        font=ui_font(text,size)
        if font.getlength(text)>width*limit:
            font=ui_font(text,max(9,int(size*width*limit/font.getlength(text))))
        pen.text((round(width*x),round(cy*height)),text,font=font,fill=colour,anchor=anchor)
    caption(p['region']+'   /   '+p['tag'],.055,.065,.052,'#68e5ee')
    caption(str(p['vmax'])+' km/h',.945,.065,.05,'#ffffff','rm')
    caption(p['short'],.055,.71,.109,'#ffffff')
    caption(tr(name),.055,.81,.062,'#9cc8e7')
    pen.line((width*.055,height*.877,width*.945,height*.877),fill='#33546b',width=1)
    caption(tr('Beveiliging'),.055,.935,.048,'#9cc8e7',limit=.51)
    caption(tr(p['safety']),.945,.935,.056,'#ffce22','rm',.36)
    return out
