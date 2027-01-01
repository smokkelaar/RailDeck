"""Printable local guide. No game calls, input events or web resources."""
from html import escape
from io import BytesIO
from functools import lru_cache
from base64 import b64encode
from keyart import render
from pathlib import Path
import re
from cab import build, fleet, PAGES
from xl_panel import project, mask_axes
from briefing import print_steps
from story_keys import instructions, tiles, legend
from i18n import get_language, tr, register

register("""Boekje afdrukken|Print guide|Handbuch drucken|Imprimer le guide|Imprimir guía|打印手册|冊子を印刷
Bovenstreep = navigatie. Menu linksboven opent de startgids. De drie rechterkolommen blijven vrij voor navigatie.|Top bar = navigation. Menu at top left opens the start guide. The three right columns are for navigation.|Balken oben = Navigation. Menü links oben öffnet die Starthilfe. Die drei rechten Spalten dienen der Navigation.|Barre en haut = navigation. Menu en haut à gauche ouvre le guide. Les trois colonnes de droite servent à naviguer.|Barra superior = navegación. Menú arriba a la izquierda abre la guía. Las tres columnas derechas son para navegar.|顶线表示导航。左上角菜单打开启动指南，右侧三列用于导航。|上線はメニュー移動。左上のメニューで起動ガイドを開きます。右の3列は移動用です。
Blader rechtsonder. De teller toont de huidige pagina en het totaal. A1 is linksboven, H4 rechtsonder.|Turn pages at bottom right. The counter shows the current page and total. A1 is top left, H4 bottom right.|Rechts unten blättern. Anzeige für Seite und Gesamtzahl. A1 links oben, H4 rechts unten.|Tournez les pages en bas à droite. Le compteur indique la page et le total. A1 en haut à gauche, H4 en bas à droite.|Cambia de página abajo a la derecha. El contador indica página y total. A1 arriba a la izquierda, H4 abajo a la derecha.|右下角翻页，显示当前页和总页数。A1 在左上角，H4 在右下角。|右下でページを切り替えます。表示は現在のページと総数です。左上がA1、右下がH4です。
Volg de nummers als controlelijst in TSW. Controleer de cabine na elke stap. Los de rem pas als je mag vertrekken.|Use the numbers as a TSW checklist. Check the cab after each step. Release brakes only when cleared to depart.|Nummern als TSW-Checkliste nutzen. Jeden Schritt im Führerstand prüfen. Bremsen erst bei Abfahrerlaubnis lösen.|Suivez les numéros dans TSW. Vérifiez la cabine à chaque étape. Desserrez les freins uniquement au départ autorisé.|Usa los números en TSW. Comprueba la cabina tras cada paso. Suelta los frenos solo con autorización de salida.|在 TSW 中按编号检查驾驶室。获得发车许可后才可缓解制动。|TSWで番号順に運転台を確認し、出発許可を得てからブレーキを解除してください。
Bij traploze hendels verandert één tik de stand met 1 of 10 procentpunten. Vaste standen en eindstops blijven gelden.|On continuous levers, tap for 1 or 10 percentage points. Detents and end stops still apply.|Stufenlose Hebel ändern sich um 1 oder 10 Prozentpunkte je Druck. Rastungen und Anschläge bleiben erhalten.|Pour les leviers continus, un appui change la position de 1 ou 10 points. Crans et butées restent actifs.|En palancas continuas, cada pulsación cambia 1 o 10 puntos porcentuales. Se respetan muescas y topes.|无级手柄每次调整 1 或 10 个百分点，仍受档位和行程限制。|無段階のレバーは1回で1または10ポイント調整します。ノッチと限界位置は維持されます。
Momentopname. Bediening verschilt per cabine en modus. Na overname door een TSC-X-hendel toont het deck alleen de stand van die as.|Snapshot. Controls vary by cab and mode. When a TSC-X lever takes over, its deck controls become read-only.|Momentaufnahme. Tasten variieren je nach Führerstand und Modus. Übernommene TSC-X-Achsen werden nur angezeigt.|Instantané. Les touches varient selon la cabine et le mode. Après la prise de contrôle par le TSC-X, la position est en lecture seule.|Captura. Los controles varían según cabina y modo. Al tomar el mando el TSC-X, su eje solo muestra la posición.|按键随驾驶室和模式变化。TSC-X 接管后，对应轴仅显示位置。|運転台やモードにより操作が変わります。TSC-Xが引き継いだ軸は位置表示のみになります。
Vasthouden|Hold down|Gedrückt halten|Maintenir|Mantener|按住|長押し
""")

def notes():
    return [tr(s) for s in (
        'Bovenstreep = navigatie. Menu linksboven opent de startgids. De drie rechterkolommen blijven vrij voor navigatie.',
        'Blader rechtsonder. De teller toont de huidige pagina en het totaal. A1 is linksboven, H4 rechtsonder.',
        'Volg de nummers als controlelijst in TSW. Controleer de cabine na elke stap. Los de rem pas als je mag vertrekken.',
        'Bij traploze hendels verandert één tik de stand met 1 of 10 procentpunten. Vaste standen en eindstops blijven gelden.',
        'Momentopname. Bediening verschilt per cabine en modus. Na overname door een TSC-X-hendel toont het deck alleen de stand van die as.')]

def coord(i):
    return chr(65+i%8)+str(i//8+1)

def route_key(keys,i,taps=1):
    label=' '.join(tr(keys[i].label).split())
    repeat=f' ×{taps}' if taps>1 else ''
    return f'{label} ({coord(i)}){repeat}'


def maps(p,d,level=65,desk=None,paths=None):
    """Breadth-first routes from Menu, including the sheet of each link."""
    status='Demo' if d.get('demo') else 'TSW 7'
    pages=['menu']
    routes={}
    result=[]
    for page in pages:
        raw=fleet(p['region'],p) if page=='fleet' else build(page,p,d,status,level)
        sheets=project(page,p,d,raw,status,level)
        if page=='menu':routes[page]=[(0,sheets[0][0])]
        for j,keys in enumerate(sheets):
            if desk:mask_axes(desk,keys)
            title=tr(PAGES[page])
            step=f' {j+1}/{len(sheets)}' if len(sheets)>1 else ''
            trail=routes[page]+[(31,sheet[31]) for sheet in sheets[:j]]
            if paths is not None:paths.setdefault(page,[]).append((trail,keys))
            path=' → '.join(f"{' '.join(tr(k.label).split())} ({coord(i)})" for i,k in routes[page])
            if j:path+=' → '+route_key(sheets[0],31,j)
            result.append((title+step,path,keys))
            for i in (*range(8),13,14,15,21,22,23,29,*range(8,32)):
                a=keys[i].action
                if a[:1]==('page',) and a[1] not in routes:
                    pages.append(a[1])
                    routes[a[1]]=trail+[(i,keys[i])]
    return result

def caption(k):
    label=tr(k.label).replace('\n',' ')
    if k.icon in ('plus','minus') and label!='' and k.label!='Neutraal' and not label.endswith(('+','–','-','−')):
        label+=' +' if k.icon=='plus' else ' −'
    detail=tr(k.detail)
    if k.action[:1] in (('hold',),('press',)):detail=tr('Vasthouden')
    if k.action[:1]==('page',) and not detail and label!=tr(PAGES[k.action[1]]):detail='› '+tr(PAGES[k.action[1]])
    return label,detail

CSS="""
@page{size:A4 portrait;margin:11mm}
*{box-sizing:border-box}body{font:10pt 'Segoe UI',sans-serif;color:#142d46;margin:auto;max-width:188mm}
h1{font-size:23pt;margin:5mm 0 2mm}h2{font-size:14pt;margin:2.5mm 0 1mm}nav{font-size:10pt;font-weight:600;color:#00635e;margin-bottom:2mm;line-height:1.3}nav strong{white-space:nowrap}
header{padding:3mm 0;border-bottom:2pt solid #147675;font-weight:bold}
aside{float:right}p{line-height:1.45}ol{line-height:1.65}
section{break-before:page}article{break-inside:avoid;margin-bottom:6mm}
main{display:grid;grid-template-columns:repeat(8,1fr);gap:.6mm 1mm}
div{height:24mm;text-align:center}
small{display:block;color:#315569;font-size:7pt;line-height:3mm}
img{display:block;width:21mm;height:21mm;margin:auto}
.story h2{color:#00635e;margin-top:5mm}.story p{font-size:11pt;margin:2mm 0}
.story article{margin:0 0 4mm}.route{display:flex;align-items:center;gap:1mm;margin:2mm 0;color:#00635e}
.route figure{margin:0;width:21mm;text-align:center;font-size:8pt;overflow-wrap:anywhere}
.route img{width:16mm;height:16mm;margin-bottom:1mm}.route b{display:block;color:#9e4010}
button{padding:3mm;cursor:pointer} @media print{button{display:none}}
"""

@lru_cache(maxsize=900)
def _png(language,art):
    buffer=BytesIO()
    render(*art).save(buffer,'PNG',compress_level=3)
    return buffer.getvalue()

def key_png(key):
    return _png(get_language(),key.display_artwork())

def export(desk,directory):
    p=desk.p
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    lang=get_language()
    filename=re.sub(r'[^\w-]','-',p['name'])
    mode='Demo' if desk.demo else 'TSW'
    path=directory/f'{filename}-{mode}-{lang}.html'
    head=f'<header><aside>{mode} · {lang.upper()}</aside>RailDeck &nbsp; / &nbsp; {escape(p["name"])}</header>'
    parts=[f'<!DOCTYPE html><html lang="{lang}"><meta charset="utf-8"><title>{escape(p["name"])}</title>',
           f'<style>{CSS}</style><button onclick="window.print()">{tr("Boekje afdrukken")}</button>',head,
           f'<h1>{tr("Startgids")}</h1>',*(f'<p>{escape(s)}</p>' for s in notes()),'<ol>']
    parts.extend(f'<li>{escape(tr(label))} &nbsp; › &nbsp; {escape(tr(PAGES[dest]))}</li>'
                 for label,dest in print_steps(p))
    parts.append('</ol>')
    paths={}
    sheets=maps(p,desk.d,desk.level,desk,paths)
    title,groups=instructions(p,desk.d,paths)
    parts.append('<section class="story">'+head+f'<h1>{escape(title)}</h1>')
    parts.append(f'<p>{escape(legend())}</p>')
    for heading,blocks in groups:
        for index,(paragraph,rows) in enumerate(blocks):
            parts.append('<article>')
            if not index:parts.append(f'<h2>{escape(heading)}</h2>')
            parts.append(f'<p>{escape(paragraph)}</p>')
            for row in rows:
                parts.append('<footer class="route">')
                for sep,i,key,hint in tiles(row):
                    name=escape(caption(key)[0])
                    data=b64encode(key_png(key)).decode('ascii')
                    parts.append(f'{sep}<figure><img alt="{name}" src="data:image/png;base64,{data}">{name} ({coord(i)})<b>{escape(hint)}</b></figure>')
                parts.append(escape(row[2])+'</footer>')
            parts.append('</article>')
    parts.append('</section>')
    for idx,(title,route,keys) in enumerate(sheets):
        if idx%2==0:parts.append('<section>'+head)
        trail=' → '.join(f'<strong>{escape(s)}</strong>' for s in route.split(' → '))
        parts.append(f'<article><h2>{escape(title)}</h2><nav>{trail}</nav><main>')
        for i,k in enumerate(keys):
            label,detail=map(escape,caption(k))
            data=b64encode(key_png(k)).decode('ascii')
            parts.append(f'<div><small>{coord(i)}</small><img alt="{label}" title="{label} {detail}" src="data:image/png;base64,{data}"></div>')
        parts.append('</main></article>')
        if idx%2:parts.append('</section>')
    if idx%2==0:parts.append('</section>')
    path.write_text(''.join(parts)+'</html>',encoding='utf-8')
    return path
