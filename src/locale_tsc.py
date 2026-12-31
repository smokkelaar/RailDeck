"""Labels for the virtual TSC-X and its calibration dialog."""
if __package__:
    from .i18n import get_language
else:
    from i18n import get_language


LANGUAGES = ('nl', 'en', 'de', 'fr', 'es', 'zh', 'ja')
_ROWS = """
Tractie|Power|Zugkraft|Traction|Tracción|牵引|力行
Treinrem|Train brake|Zugbremse|Frein du train|Freno del tren|列车制动|列車ブレーキ
Locrem|Loco brake|Lokbremse|Frein direct|Freno indep.|单独制动|単独ブレーキ
Bevestig|Acknowledge|Bestätigen|Acquitter|Confirmar|确认|確認
Vrij|Release|Frei|Libérer|Liberar|解除|解除
Vrijgeven|Release|Freigeben|Libérer|Liberar|解除|解除
Bevel|Override|Befehl|Franchir|Rebase|强制通过|強制通過
Beveiliging|Protection|Zugsicherung|Protection|Protección|列车防护|保安装置
Deur links|Left doors|Türen links|Portes G|Puertas izq.|左侧车门|左ドア
Deur rechts|Right doors|Türen rechts|Portes D|Puertas der.|右侧车门|右ドア
Links|Left doors|Türen links|Portes à gauche|Puertas izquierdas|左侧车门|左ドア
Rechts|Right doors|Türen rechts|Portes à droite|Puertas derechas|右侧车门|右ドア
Licht|Lights|Licht|Feux|Luces|车灯|ライト
Frontlicht|Headlights|Spitzenlicht|Feux avant|Luces delanteras|前照灯|前照灯
Wisser|Wiper|Wischer|Essuie-glace|Limpiaparab.|雨刷|ワイパー
Wissers|Wipers|Scheibenwischer|Essuie-glaces|Limpiaparabrisas|雨刷|ワイパー
Tyfoon|Horn|Horn|Avertisseur|Bocina|鸣笛|警笛
Zand|Sand|Sanden|Sablage|Arenero|撒砂|砂まき
NOODREM|EMERGENCY BRAKE|NOTBREMSE|FREIN D’URGENCE|FRENO DE EMERGENCIA|紧急制动|非常ブレーキ
Noodrem|Emergency brake|Notbremse|Frein d’urgence|Freno de emergencia|紧急制动|非常ブレーキ
Vooruit|Forward|Vorwärts|Avant|Adelante|前进|前進
Neutraal / uit|Neutral / off|Neutral / aus|Neutre / arrêt|Neutro / apagado|空挡 / 关闭|中立 / 切
Achteruit|Reverse|Rückwärts|Arrière|Atrás|后退|後進
Sleutel|Master key|Hauptschlüssel|Clé principale|Llave maestra|主控钥匙|マスコンキー
ACTIEF|ACTIVE|AKTIV|ACTIF|ACTIVO|已启用|操作可
KIJKEN|VIEW ONLY|ANZEIGE|LECTURE|SOLO VER|仅查看|表示のみ
Kalibreer|Calibrate|Kalibrieren|Calibrer|Calibrar|校准|調整
Virtueel|Virtual|Virtuell|Virtuel|Virtual|虚拟|仮想
Verbonden|Connected|Verbunden|Connecté|Conectado|已连接|接続済み
RailDeck · TSC-X kalibreren|RailDeck · Calibrate TSC-X|RailDeck · TSC-X kalibrieren|RailDeck · Calibrer le TSC-X|RailDeck · Calibrar el TSC-X|RailDeck · 校准 TSC-X|RailDeck · TSC-X の調整
Kalibreren|Calibration|Kalibrierung|Calibrage|Calibración|校准|調整
Vernieuwen|Refresh|Aktualisieren|Actualiser|Actualizar|刷新|更新
Automatisch|Automatic|Automatisch|Automatique|Automático|自动选择|自動選択
Geen|None|Keine|Aucun|Ninguno|无|なし
HENDELS|LEVERS|HEBEL|LEVIERS|PALANCAS|操纵杆|レバー
Kies de as en leg beide eindstanden vast met Los en Vol.|Select an axis and use Min and Max to record both ends of travel.|Achse wählen und beide Endlagen mit Min und Max erfassen.|Choisissez un axe et enregistrez ses deux butées avec Min et Max.|Elige un eje y guarda los extremos con Mín y Máx.|选择轴，然后用“最小”和“最大”记录两端的位置。|軸を選び、「最小」と「最大」で両端の位置を記録します。
Functie|Function|Funktion|Fonction|Función|功能|機能
As|Axis|Achse|Axe|Eje|轴|軸
Ruwe positie|Raw position|Rohwert|Position brute|Posición original|原始位置|入力位置
Los|Min|Min|Min|Mín|最小|最小
Vol|Max|Max|Max|Máx|最大|最大
Uitvoer|Output|Ausgabe|Sortie|Salida|输出|出力
Omkeren|Invert|Umkehren|Inverser|Invertir|反向|反転
KNOPPEN|BUTTONS|TASTEN|BOUTONS|BOTONES|按钮|ボタン
Klik op Leer en druk één knop in, of vul een nummer in. Leeg is uit.|Click Learn and press one button, or enter its number. Leave blank to disable.|Lernen wählen und eine Taste drücken oder die Nummer eingeben. Leer lassen zum Deaktivieren.|Cliquez sur Affecter et appuyez sur un bouton ou entrez son numéro. Laissez vide pour désactiver.|Pulsa Asignar y presiona un botón o escribe su número. Déjalo vacío para desactivar.|点击“学习”后按一个按钮，或输入按钮编号。留空可禁用。|「割当」を選んでボタンを押すか、番号を入力します。空欄のままにすると無効になります。
Leer|Learn|Lernen|Affecter|Asignar|学习|割当
Stop|Stop|Stopp|Arrêter|Parar|停止|中止
Wis|Clear|Löschen|Effacer|Borrar|清除|消去
TSC-X inschakelen|Enable TSC-X|TSC-X aktivieren|Activer le TSC-X|Activar el TSC-X|启用 TSC-X|TSC-X を有効にする
Opslaan|Save|Speichern|Enregistrer|Guardar|保存|保存
Annuleren|Cancel|Abbrechen|Annuler|Cancelar|取消|キャンセル
Apparaat niet beschikbaar. Sluit het aan en klik op Vernieuwen.|Device unavailable. Connect it and click Refresh.|Gerät nicht verfügbar. Anschließen und auf Aktualisieren klicken.|Appareil indisponible. Branchez-le et cliquez sur Actualiser.|Dispositivo no disponible. Conéctalo y pulsa Actualizar.|设备不可用。连接设备后点击“刷新”。|機器を使用できません。接続して「更新」を押してください。
Kies eerst een beschikbare as.|Select an available axis first.|Zuerst eine verfügbare Achse wählen.|Sélectionnez d’abord un axe disponible.|Elige primero un eje disponible.|请先选择可用的轴。|使用できる軸を選んでください。
{lever} vastgelegd op {value}.|Recorded {lever} at {value}.|{lever} bei {value} erfasst.|Position enregistrée pour {lever} à {value}.|Posición guardada para {lever} al {value}.|已将{lever}记录为 {value}。|{lever}を {value} で記録しました。
{action} · Laat alle knoppen los en druk daarna op één knop.|{action} · Release all buttons, then press one.|{action} · Alle Tasten loslassen und dann eine Taste drücken.|{action} · Relâchez tous les boutons, puis appuyez sur un seul.|{action} · Suelta todos los botones y pulsa solo uno.|{action} · 松开所有按钮，然后按一个按钮。|{action} · すべてのボタンを離してから、1 つだけ押してください。
Geen TSC-X verbonden. Sluit het apparaat aan en klik op Vernieuwen.|No TSC-X connected. Connect the device and click Refresh.|Kein TSC-X verbunden. Gerät anschließen und auf Aktualisieren klicken.|Aucun TSC-X connecté. Branchez l’appareil et cliquez sur Actualiser.|No hay ningún TSC-X conectado. Conecta el dispositivo y pulsa Actualizar.|未连接 TSC-X。连接设备后点击“刷新”。|TSC-X が接続されていません。接続して「更新」を押してください。
Ingedrukt|Pressed|Gedrückt|Boutons enfoncés|Pulsados|已按下|押下中
Knop {number} gekoppeld aan {action}.|Button {number} assigned to {action}.|Taste {number} für {action} zugewiesen.|Bouton {number} affecté à {action}.|Botón {number} asignado a {action}.|按钮 {number} 已分配给“{action}”。|ボタン {number} に「{action}」を割り当てました。
Sluit de TSC-X aan voordat je hem inschakelt.|Connect the TSC-X before enabling it.|TSC-X vor dem Aktivieren anschließen.|Branchez le TSC-X avant de l’activer.|Conecta el TSC-X antes de activarlo.|请先连接 TSC-X，再启用它。|有効にする前に TSC-X を接続してください。
As {name} is dubbel toegewezen.|Axis {name} is assigned twice.|Achse {name} ist doppelt belegt.|L’axe {name} est affecté deux fois.|El eje {name} está asignado dos veces.|轴 {name} 已重复分配。|軸 {name} が重複しています。
As {name} ontbreekt. Kies een beschikbare as of Geen.|Axis {name} is missing. Select an available axis or None.|Achse {name} fehlt. Eine verfügbare Achse oder Keine wählen.|L’axe {name} manque. Choisissez un axe disponible ou Aucun.|Falta el eje {name}. Elige un eje disponible o Ninguno.|找不到轴 {name}。请选择可用的轴或“无”。|軸 {name} が見つかりません。使用できる軸か「なし」を選んでください。
{lever} · Leg Los en Vol verder uit elkaar vast.|{lever} · Set Min and Max further apart.|{lever} · Min und Max mit größerem Abstand erfassen.|{lever} · Écartez davantage les positions Min et Max.|{lever} · Aumenta la separación entre Mín y Máx.|{lever} · 请增大最小位置和最大位置之间的距离。|{lever} · 最小と最大の位置をもっと離してください。
{action} · Gebruik een knopnummer van 1 t/m 32.|{action} · Enter a button number from 1 to 32.|{action} · Tastennummer von 1 bis 32 eingeben.|{action} · Saisissez un numéro de bouton de 1 à 32.|{action} · Escribe un número de botón del 1 al 32.|{action} · 请输入 1 至 32 的按钮编号。|{action} · 1～32 のボタン番号を入力してください。
Knop {number} is dubbel toegewezen.|Button {number} is assigned twice.|Taste {number} ist doppelt belegt.|Le bouton {number} est affecté deux fois.|El botón {number} está asignado dos veces.|按钮 {number} 已重复分配。|ボタン {number} が重複しています。
Koppel eerst een as of knop.|Assign an axis or button first.|Zuerst eine Achse oder Taste zuweisen.|Affectez d’abord un axe ou un bouton.|Asigna primero un eje o botón.|请先分配一个轴或按钮。|先に軸かボタンを割り当ててください。
Opslaan mislukt. Controleer de instellingen en probeer opnieuw.|Could not save. Check the settings and try again.|Speichern fehlgeschlagen. Einstellungen prüfen und erneut versuchen.|Échec de l’enregistrement. Vérifiez les paramètres et réessayez.|No se pudo guardar. Comprueba los ajustes e inténtalo de nuevo.|保存失败。请检查设置后重试。|保存できませんでした。設定を確認して再試行してください。
"""

_TEXTS = {row[0]:row for row in (line.split('|') for line in _ROWS.strip().splitlines())}


def tr(text, **values):
    """Translate a fixed label first, then insert unmodified values."""
    row = _TEXTS.get(text)
    if row:
        language = get_language()
        text = row[LANGUAGES.index(language)] if language in LANGUAGES else row[0]
    return text.format(**values) if values else text
