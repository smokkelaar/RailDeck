"""8 x 4 XL projection shared by USB, desktop, finder and printable guides."""
from dataclasses import replace
from layout import Key, nav
from desk import Desk
from cab import build, ranges, PAGES, normalized
from profiles import UNKNOWN
from i18n import tr, register
import precision


register("""Boekje|Guide|Handbuch|Guide|Manual|手册|冊子
Startgids|Start guide|Starthilfe|Démarrage|Guía inicial|启动指南|起動ガイド
Startvolgorde|Start sequence|Startfolge|Séquence|Secuencia|启动顺序|起動手順
Stroomafnemer op|Raise panto|Bügel hoch|Lever panto|Subir panto|升弓|パンタ上昇
Hoofdschakelaar aan|Breaker on|HS ein|Fermer DJ|Cerrar disyuntor|合主断|主遮断器入
Motor starten|Start engine|Motor starten|Démarrer moteur|Arrancar motor|启动引擎|機関始動
Remmen lossen|Release brakes|Bremsen lösen|Desserrer freins|Soltar frenos|缓解制动|ブレーキ解除
Deuren dicht|Close doors|Türen zu|Fermer portes|Cerrar puertas|关门|ドア閉
Controleer druk|Check pressure|Druck prüfen|Vérifier pression|Revisar presión|检查压力|圧力確認
Controleer rem|Check brake|Bremse prüfen|Vérifier frein|Revisar freno|检查制动|ブレーキ確認
Kies richting|Set direction|Richtung wählen|Choisir sens|Elegir sentido|选择方向|方向選択
Parkeerrem los|Release parking|Feststellbr. lösen|Desserrer parking|Soltar estacion.|松停车制动|駐車解除
Startgids op het menu. Volg de nummers en controleer elke stap in de cabine.|Follow the numbered menu guide and verify each step in the cab.|Nummern im Menü folgen und jeden Schritt im Führerstand prüfen.|Suivez les numéros du menu et vérifiez chaque étape en cabine.|Sigue los números del menú y verifica cada paso en cabina.|按菜单编号操作并在驾驶室确认每一步。|メニューの番号順に運転台で各手順を確認してください。""")
HINT='Startgids op het menu. Volg de nummers en controleer elke stap in de cabine.'
NAV={5:('rijden','train'),6:('opstart','key'),7:('standen','levers'),
     13:('licht','light'),14:('cabine','seat'),15:('safety','warning'),
     21:('techniek','bolt'),22:('meters','gauge'),23:('deck','settings'),29:('fleet','map')}
BODY=tuple(r*8+c for r in range(1,4) for c in range(5))
EMPTY=Key('')

def checklist(p):
    if p is UNKNOWN:return []
    s=p['short']
    steps=[('Controleer rem','rijden'),('Cabine aan','opstart')]
    if s=='XC 220':
        steps=[('Max. rem','opstart'),('Sleutel','opstart'),('Motor starten','opstart'),('Min. rem','opstart')]
    elif s=='LU 1972':
        steps=[(k,'opstart') for k in ('Stuursleutel','Stuurstroom','Rijsleutel','Dodeman')]
    elif s in ('Rotem','Palm Cloud'):
        steps=[(k,'opstart') for k in ('Max. rem','Sleutel','Cabine klaar','Pomp','Generator','Motor aan','Remkraan')]
    elif s in ('AC4400','GP38-2','SD40-2','SD40 TTC','HSP46','F40PH','CTC-3','CTC-5','Arrow III','NJT ML'):
        steps=[('Max. rem','rijden'),('Sleutel','opstart'),('Remkraan','opstart')]
        if s!='CTC-5':steps.extend([('Motor aan','opstart'),('Generator','opstart')])
        if s in ('AC4400','GP38-2','SD40-2','SD40 TTC'):steps.append(('MU-2A','opstart'))
    elif p['kind']=='steam':
        steps=[('Cilinders','opstart'),('Ejector kl.','opstart')]
    elif p['icm']:
        steps+= [('Rijden','opstart'),('Compressor','opstart'),('Treinspan.','opstart'),('EP-rem','opstart')]
    elif p['kind'] in ('electric','emu') or s in ('DB 766','766 TTC'):
        steps+= [('Stroomafnemer op','opstart'),('Hoofdschakelaar aan','opstart')]
    elif p['kind'] in ('diesel','dmu'):
        steps.append(('Motor starten','opstart'))
    steps.extend([('Controleer druk','meters'),(p['safety'],'safety'),('Frontsein','licht')])
    if not p['freight'] and p['kind']!='steam':steps.append(('Deuren dicht','rijden'))
    steps.append(('Kies richting','opstart' if s=='LU 1972' else 'rijden'))
    if s=='SNG 3':steps.append(('Parkeerrem los','sng'))
    if p['icm']:steps.append(('Rempen','opstart'))
    steps.append(('Remmen lossen','rijden'))
    return steps

def guide(p):
    icons={page:icon for page,icon in NAV.values()}
    return [nav(label,icons.get(page,'levers'),page,'cyan',detail=f'{i:02} · '+tr(PAGES[page]))
            for i,(label,page) in enumerate(checklist(p),1)]

def lever_rows(p,d,controls):
    """The original notch keys stay available on the second sheet."""
    rows=[]
    for role,base in [('power',0),('brake',3)]:
        triple=controls[base:base+3]
        name,steps=ranges(p,d).get(role,('',()))
        levels=precision.grid(p['short'],role,tuple(steps),bool(d.get('demo')))
        if not levels or not any(k.action[:2]==('step',name) for k in triple):
            rows.extend([triple[0],EMPTY,triple[2],EMPTY,triple[1]])
            continue
        pos=precision.position(levels,d.get(name))
        tone='green' if role=='power' else 'orange'
        title='Tractie' if role=='power' else 'Rem'
        def adjust(delta):
            ok=pos is not None and 0<=pos+(1 if delta>0 else -1)<len(levels)
            action=('step',name,levels,delta,False) if ok else ()
            return Key(f'{delta:+d}%', '',tone if ok else 'gray',action,title)
        detail=f'{precision.percent(levels,pos)}%' if pos is not None else '–'
        rows.extend([adjust(-10),adjust(-1),replace(triple[2],detail=detail),adjust(1),adjust(10)])
    return rows

def project(page,p,d,raw,status,level):
    """Keep cab-specific actions intact. Only omit links already in the rail."""
    menu=raw if page=='menu' else build('menu',p,d,status,level)
    out=[EMPTY]*32
    out[0]=nav('Menu','menu','menu','yellow',page=='menu',p['short'] if d else status)
    out[1:3]=menu[1:3]
    out[3:5]=menu[30:32]
    for i,(dest,icon) in NAV.items():
        out[i]=nav(PAGES[dest],icon,dest,'purple' if i in (23,29) else 'blue',dest==page)
    common={k.action for k in out if k.action}
    common.add(('fleet',))
    body=[]
    if page=='menu' and d and p is not UNKNOWN:
        body=guide(p)
        body.extend([EMPTY]*(15-len(body)))
    if page=='rijden':
        body=lever_rows(p,d,raw[24:30])+[raw[i] for i in (16,17,18,8,9)]
    normal=page not in ('fleet','lang','pis','pis_letters','pis_results','deuren')
    for i,k in enumerate(raw):
        if page=='standen' and i==16 and body:
            body.extend([EMPTY]*(-len(body)%15))
        if not (k.label or k.icon or k.detail or k.action):continue
        if normal and i in (1,2) and k.detail in ('km/h','Limiet'):continue
        if page=='rijden' and i in (16,17,18,8,9):continue
        if page=='menu' and k.action[:1]==('page',) and k.detail and k.action in common:
            body.append(k)
            continue
        if normal and i==7 and k.action==('page','beeld'):continue
        if page=='rijden' and 24<=i<=29 and k in body[:10]:continue
        if normal and 24<=i<=29 and page!='rijden' and k==menu[i]:continue
        if k.action and k.action in common:continue
        if k.action[:1]==('page',) and k.action[1] in ('menu','meters') and not k.detail:continue
        if k==menu[1] or k==menu[2]:continue
        body.append(k)
    sheets=[]
    for offset in range(0,max(len(body),1),15):
        keys=out.copy()
        for i,k in zip(BODY,body[offset:offset+15]):keys[i]=k
        sheets.append(keys)
    count=len(sheets)
    if count>1:
        for i,keys in enumerate(sheets):
            for slot,label,delta in ((30,'Vorige',-1),(31,'Volgende',1)):
                keys[slot]=Key(label,'left' if delta<0 else 'right','purple',('sheet',page,(i+delta)%count),f'{i+1}/{count}')
    return sheets

class Panel(Desk):
    sheet=0
    def goto(self,page):
        self.sheet=0
        super().goto(page)

    def sheets(self):
        pages=project(self.page,self.p,self.d,super().keys(),self.sim.status if self.sim else 'Demo',self.level)
        for keys in pages:mask_axes(self,keys)
        return pages

    def keys(self):
        pages=self.sheets()
        self.sheet=min(self.sheet,len(pages)-1)
        return pages[self.sheet]

    def down(self,i,a=None,repeat=True):
        if a is None:a=self.keys()[i].action
        if a and owned(self,a):return
        if a and a[0]=='step' and a[1] in ('CombinedHandle','Throttle','TrainBrake') and len(a[2])>=76:
            if precision.position(a[2],self.d.get(a[1])) is None:return
        if a and a[0] in ('page','sheet','fleet','region'):
            # Do not keep adjusting a hidden lever while browsing.
            for index in list(self.held):
                if index<32 and self.held[index][0][0] not in ('page','sheet'):
                    self.up(index)
        if a and a[0]=='sheet':
            if a[1]==self.page:
                self.alerts.clear()
                self.sheet=a[2]
            return
        if a and a[0]=='region':
            self.sheet=0
            self.alerts.clear()
        super().down(i,a,repeat)

    def axis(self,role,value):
        if role not in self.panel.armed:super().axis(role,value)

    def repeat_keys(self,now):
        for i,(action,_,_) in list(self.held.items()):
            if i<32 and owned(self,action):self.up(i)
        super().repeat_keys(now)


def owned(desk,action):
    armed=desk.panel.armed
    if not armed or len(action)<2:return False
    op,name=action[:2]
    if op in ('voyager_min','voyager_max'):return 'brake' in armed
    if op=='key':
        if name in ('A','D') and desk.p['combined']:return bool(armed & {'power','brake'})
        return {'A':'power','D':'power',"'":'brake',';':'brake','[':'loco',']':'loco'}.get(name) in armed
    if op not in ('step','set','hold','press'):return False
    if name=='CombinedHandle':
        # The same control can cross coast. Match the requested side.
        routes=ranges(desk.p,desk.d)
        if 'power' not in routes:return False
        rest=routes['power'][1][0]
        goal=action[2][-1] if op=='step' else action[2]
        if goal==rest:goal=desk.d.get(name,rest)
        return ('power' if goal>rest else 'brake') in armed
    return {'Throttle':'power','TrainBrake':'brake','LocoBrake':'loco','ArrowHandle':'power'}.get(name) in armed


def feedback(desk):
    values=normalized(desk.p,desk.d)
    for role,(name,steps) in ranges(desk.p,desk.d).items():
        if role not in values:continue
        levels=precision.grid(desk.p['short'],role,tuple(steps),bool(desk.d.get('demo')))
        if levels:
            pos=precision.position(levels,desk.d.get(name))
            if pos is not None:values[role]=precision.percent(levels,pos)/100
    return values


def mask_axes(desk,keys):
    if not desk.panel.armed:return
    seen=set()
    levels=feedback(desk)
    for i,k in enumerate(keys):
        if k.label in ('+1%','-1%','+10%','-10%'):
            role='power' if k.detail=='Tractie' else 'brake'
            if role in desk.panel.armed:keys[i]=EMPTY
            continue
        if i in (10,18) and k.label in ('Nul','Rem los') and k.detail.endswith('%'):
            role='power' if i==10 else 'brake'
            if role in desk.panel.armed:
                keys[i]=Key('Tractie' if role=='power' else 'Rem','levers','gray',(),
                            'TSC-X '+k.detail)
                seen.add(role)
                continue
        if not owned(desk,k.action):continue
        name=k.action[1]
        role='power' if name in ('Throttle','ArrowHandle','A','D') else 'loco' if name in ('LocoBrake','[',']') else 'brake'
        if name=='CombinedHandle':
            role='power' if (k.action[0]=='step' and k.action[2][-1]>k.action[2][0]) or k.tone=='green' else 'brake'
        keys[i]=EMPTY
        if role not in seen:
            title={'power':'Tractie','brake':'Rem','loco':'Locrem'}[role]
            value=levels.get(role)
            keys[i]=Key(title,'levers','gray',(),'TSC-X' if value is None else f'TSC-X {value:.0%}')
            seen.add(role)


def locations(desk,items):
    cache={}
    status=desk.sim.status if desk.sim else 'Demo'
    for item in items:
        if item.page in cache:continue
        raw=build(item.page,desk.p,desk.d,status,desk.level)
        cache[item.page]=project(item.page,desk.p,desk.d,raw,status,desk.level)
        for keys in cache[item.page]:mask_axes(desk,keys)
    result=[]
    for item in items:
        pages=cache[item.page]
        matches=[(j,i,key) for j,keys in enumerate(pages) for i,key in enumerate(keys)
                 if key.action==item.key.action]
        if not matches:continue
        j,i,key=min(matches,key=lambda m:m[2].label!=item.key.label)
        suffix=f' {j+1}/{len(pages)}' if len(pages)>1 else ''
        result.append(replace(item,index=i,key=key,sheet=j,page_label=item.page_label+suffix))
    return result
