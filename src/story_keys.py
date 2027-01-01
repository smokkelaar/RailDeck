"""Resolve illustrated startup instructions against the actual XL sheets."""
from briefing import briefing, power_source
from i18n import register, tr

register("""Begin elke rij bij Menu. Volg de pijlen en bedien alleen wat nog nodig is. / = kies één kant. Controleer de stand in TSW.|Start each row at Menu. Follow the arrows and operate only what is needed. / = choose one side. Check the state in TSW.|Jede Zeile beginnt im Menü. Folge den Pfeilen und bediene nur, was noch nötig ist. / = eine Seite wählen. Zustand in TSW prüfen.|Partez du menu à chaque ligne. Suivez les flèches et utilisez uniquement les commandes nécessaires. / = un seul côté. Vérifiez dans TSW.|Empieza cada fila en Menú. Sigue las flechas y usa solo lo necesario. / = elige un lado. Comprueba el estado en TSW.|每行从菜单开始。按箭头操作，只按需要的键。/ 表示选择一侧。在 TSW 中确认状态。|各行はメニューから始めます。矢印に沿って必要なキーだけを操作してください。/ は片側を選択。TSW で状態を確認します。
Controle in cabine|Check in cab|Im Führerstand prüfen|Vérifier en cabine|Revisar en cabina|在驾驶室确认|運転台で確認
Aflezen|Read only|Ablesen|Lire|Consultar|查看|表示のみ
Bij bovenleiding|Overhead power|Oberleitung|Sous caténaire|Con catenaria|接触网供电|架線使用時
Bij dieselbedrijf|Diesel mode|Dieselbetrieb|Mode diesel|Modo diésel|柴油模式|ディーゼル時""")

def legend():
    return tr('Begin elke rij bij Menu. Volg de pijlen en bedien alleen wat nog nodig is. / = kies één kant. Controleer de stand in TSW.')

def instructions(p,d,paths):
    title,groups=briefing(p,d)
    source=power_source(p)
    def row(page,*targets,note='',choice=False):
        rows=[]
        for target in targets or (None,):
            match=None
            for trail,keys in paths.get(page,[]):
                if target is None:
                    match=(trail,None)
                    break
                for i,k in enumerate(keys):
                    if i<8 or i%8>=5 or k.navigation:continue
                    if not k.action and not (k.detail=='Cabine klaar' and 'Cabine klaar' in targets):continue
                    if callable(target):
                        ok=target(k)
                    else:
                        ok=k.label in (target if isinstance(target,tuple) else (target,))
                    if ok:
                        match=(trail,(i,k))
                        break
                if match:break
            if not match:continue
            trail,button=match
            if not rows or rows[-1][0]!=trail or len(rows[-1][1])+len(trail)>=7:
                rows.append((trail,[],tr(note) if note else '',choice))
            if button and button not in rows[-1][1]:rows[-1][1].append(button)
        return rows or [([],[],(tr(note)+' · ' if note else '')+tr('Controle in cabine'),False)]

    def start():
        if p['short']=='Arrow III':return row('opstart','Remkraan','Tractiestroom')
        if source=='wire':return row('opstart','Panto +','HS +')
        if source=='dual':
            return row('opstart','Panto +','HS +',note='Bij bovenleiding')+row('opstart','Motor +',note='Bij dieselbedrijf')
        if source=='icm':return row('opstart','Rijden','Compressor','Treinspan.','EP-rem')
        if source=='tube':return row('opstart','Stuursleutel','Stuurstroom','Rijsleutel','Dodeman')
        if source=='voyager':return row('opstart','Max. rem','Sleutel','Motor +','Min. rem')
        if source=='steam':return row('opstart','Cilinders',lambda k:k.label=='Ejector kl.' and k.icon=='plus')
        if source=='cab':
            if p['short'] in ('Rotem','Palm Cloud'):
                return row('opstart','Cabine klaar','Pomp','Generator','Motor aan','Remkraan')
            return row('opstart','Remsleutel','Remkraan','Motor aan','Generator')
        return row('opstart','Remkraan','Pomp +',('Motor +','Motor aan'),'Generator','MU-2A')

    def depart():
        rows=row('rijden',('Vooruit','Richting +'))
        if source=='icm':rows+=row('opstart','Rempen')
        rows+=row('rijden',('Rem los','Rem losser'),
                  lambda k:(k.label=='+1%' and k.detail=='Tractie') or
                  (k.icon=='plus' and k.label in ('Tractie','Snelheid','Vermogen')))
        axes=[k.detail for _,keys in paths.get('rijden',[]) for k in keys if k.detail.startswith('TSC-X')]
        if axes:rows.append(([],[],'TSC-X',False))
        return rows

    first=[] if source=='steam' else [row('opstart') if source in ('tube','voyager') else row('opstart','Sleutel')]
    first.append(start())
    checks=[] if source=='steam' else [row('meters',note='Aflezen')]
    rules=row('licht',('Frontsein','Front +'))
    if p['safety']!='Geen':
        rules+=row('safety',(p['safety'],p['safety']+' aan')) if any(
            k.label in (p['safety'],p['safety']+' aan') and k.action and not k.navigation
            for _,keys in paths.get('safety',[]) for k in keys[8:]) else row('safety')
    checks.append(rules)
    options=[]
    if len(groups[2][1])>1:options.append(row('licht',('Reizigers','Treinlicht','Trein aan')))
    options.append(row('deck','Dimmen') if source=='steam' else row('licht',('Cabine','Cabine\nlicht')))
    leave=[]
    if not p['freight'] and source!='steam':leave.append(row('rijden','Links','Rechts',choice=True))
    if p['short']=='SNG 3':leave.append(row('sng','Parkeer los'))
    leave.append(depart())
    return title,[(heading,list(zip(paragraphs,rows,strict=True)))
                  for (heading,paragraphs),rows in zip(groups,(first,checks,options,leave),strict=True)]

def tiles(row):
    trail,buttons,note,choice=row
    for j,(i,k) in enumerate(trail+buttons):
        sep='' if not j else '/' if choice and j>len(trail) else '→'
        yield sep,i,k,tr('Vasthouden') if k.action[:1] in (('hold',),('press',)) else ''
