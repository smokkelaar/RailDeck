"""Small runtime catalogue. Commands and train identifiers stay untranslated."""
import ctypes
import locale
import os
from pathlib import Path
import re
import sys

LANGUAGES={'nl':'Nederlands', 'en':'English', 'de':'Deutsch', 'fr':'Français',
           'es':'Español', 'zh':'简体中文', 'ja':'日本語'}
LANG_PATH=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'RailDeck'/'language.code'
_lang='nl'
_tables={key:{} for key in LANGUAGES}


def get_language():
    return _lang


def installer_language(folder):
    # NSIS saves a numeric UI language next to the executable. Keep an
    # explicit in-app choice ahead of this default across reinstalls.
    try:
        raw=(folder/'RailDeck.install.ini').read_bytes()
        text=raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig')
        value=re.search(r'^Language=(\d+)\s*$',text,re.MULTILINE)
        if value:
            tag=locale.windows_locale.get(int(value[1]),'').split('_')[0]
            if tag in LANGUAGES:return tag
    except (OSError,ValueError):
        pass
    return None


def initial_language():
    try:
        lang=LANG_PATH.read_text('utf8').strip()
        if lang in LANGUAGES:return lang
    except (OSError,ValueError):
        pass
    if getattr(sys,'frozen',False):
        selected=installer_language(Path(sys.executable).parent)
        if selected:return selected
    try:
        ui=ctypes.windll.kernel32.GetUserDefaultUILanguage()
        lang=locale.windows_locale.get(ui,'').split('_')[0]
        if lang in LANGUAGES:return lang
    except (AttributeError,OSError):
        pass
    return 'en'


def set_language(lang,save=False):
    global _lang
    if lang not in LANGUAGES:raise ValueError(lang)
    if save:
        LANG_PATH.parent.mkdir(parents=True,exist_ok=True)
        tmp=LANG_PATH.with_suffix('.tmp')
        tmp.write_text(lang,'utf8')
        tmp.replace(LANG_PATH)
    _lang=lang


def register(rows):
    for line in rows.strip().splitlines():
        if not line or line.startswith('#'):continue
        row=line.replace('\\n','\n').split('|')
        if len(row)!=len(LANGUAGES) or not all(row):raise ValueError(line)
        for lang,value in zip(LANGUAGES,row):
            if row[0] in _tables[lang] and _tables[lang][row[0]]!=value:raise ValueError(row[0])
            _tables[lang][row[0]]=value


def tr(text):
    if not text or _lang=='nl' or not isinstance(text,str):return text
    table=_tables[_lang]
    if text in table:return table[text]
    if text.startswith('Open ×'):return tr('Open')+text[4:]
    if text.endswith(' rijtuigen)'):
        head,_,tail=text.rpartition('(')
        if head:return head+'('+tr(tail[:-1])+')'
    if '\n' in text:return '\n'.join(tr(t) for t in text.splitlines())
    if text[-2:] in (' +',' –',' −',' <',' >'):return tr(text[:-2])+text[-2:]
    match=re.fullmatch(r'(Lamp|Licht|Stand|Rem|Stel|Vak|Rij|Rijtuig|Buiten|Stelgroep) (\d+)',text)
    if match:return tr(match[1])+' '+match[2]
    match=re.fullmatch(r'Stel (\d+) (gekozen|uit selectie)',text)
    if match:return tr('Stel '+match[1])+' '+tr(match[2])
    return text


from locale_deck import ROWS as deck_text
from locale_messages import ROWS as message_text
register(deck_text)
register(message_text)
register("""
Taal|Language|Sprache|Langue|Idioma|语言|言語
Taal kiezen|Select language|Sprache wählen|Choisir la langue|Elegir idioma|选择语言|言語を選択
Kies een taal op het deck. RailDeck onthoudt je keuze.|Choose a language on the deck. RailDeck saves your choice.|Sprache am Deck wählen. RailDeck speichert die Auswahl.|Choisissez une langue sur le deck. RailDeck enregistre ce choix.|Elige un idioma en el panel. RailDeck guardará tu elección.|请在面板上选择语言。RailDeck 将记住你的选择。|デッキで言語を選択してください。設定は保存されます。
Open het vergrote linkerscherm in de SNG. Kies een stel, Wijzigen, een letter en daarna het station.|Enlarge the left SNG display. Select a unit, Change, a letter and then the station.|Linkes SNG-Display vergrößern. Einheit, Ändern, Buchstabe und Bahnhof wählen.|Agrandissez l’écran gauche du SNG. Choisissez la rame, Modifier, une lettre et la gare.|Amplía la pantalla izquierda del SNG. Elige unidad, Cambiar, letra y estación.|放大 SNG 左侧屏幕。依次选择车组、修改、字母和车站。|SNG の左画面を拡大し、編成、変更、文字、駅の順に選んでください。
Kies een stel, druk op Wijzigen en selecteer via A – Z en Stations de bestemming.|Select a unit, press Change, then choose a destination with A – Z and Stations.|Einheit und Ändern wählen, dann mit A – Z und Bahnhöfe das Ziel festlegen.|Choisissez la rame puis Modifier. Utilisez A – Z et Gares pour choisir la destination.|Elige la unidad y pulsa Cambiar. Selecciona el destino con A – Z y Estaciones.|选择车组并按修改，然后用 A – Z 和车站选择目的地。|編成と変更を選び、A – Z と駅から行先を指定します。
Controleer de keuze op de SNG. De vakken tellen per rij van links naar rechts.|Check the selection on the SNG display. Count across each row from left to right.|Am SNG-Display prüfen. Die Felder je Reihe von links nach rechts zählen.|Vérifiez sur l’écran du SNG. Comptez les cases de gauche à droite par ligne.|Comprueba la selección en el SNG. Cuenta cada fila de izquierda a derecha.|请核对 SNG 显示屏。每行从左到右计数。|SNG 画面で確認し、各行を左から右に数えてください。
""")
