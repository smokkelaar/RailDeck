"""Train controls in NL, EN, DE, FR, ES, ZH and JA order."""
ROWS=r"""
Hoornreeks|Sequence|Hornfolge|Séquence|Secuencia|鸣笛序列|警笛パターン
Besturing|Control|Steuerung|Commande|Control|控制|制御
Regel./pomp|Ctrl & pump|Strg./Pumpe|Cmd./pompe|Mando/bomba|控制和油泵|制御・燃料ポンプ
Remkraan|Brake cut-in|Bremse ein|Activer frein|Act. freno|制动投入|ブレーキ入
Cabine klaar|Cab setup|Führerstand|Config. cab.|Prep. cabina|司机室设置|運転台設定
Oefenen|Practice|Üben|Exercice|Practicar|练习|練習
Leidend|Lead|Führend|Menante|Cabeza|本务|先頭
Volgloc|Trail|Geführt|Menée|Remolcada|补机|従位
Personen|Passenger|Reisezug|Voyageurs|Viajeros|客运|旅客
Goederen|Freight|Güterzug|Fret|Mercancías|货运|貨物
Motor aan|Engine run|Motor ein|Marche mot.|Motor act.|发动机运行|機関運転
Generator|Gen. field|Erregung|Excitation|Excitación|励磁|発電機界磁
Tractiestroom|Traction|Zugkraft|Traction|Tracción|牵引|力行回路
Parkeerrem|Park brake|Feststellbr.|Frein parc|Freno est.|停车制动|駐車ブレーキ
Stuurstand|Enable cab|Führerstand|Activer cab.|Activar cab.|激活驾驶台|運転台入
Kraan|Valve|Ventil|Valve|Válvula|阀门|弁
Remhendel|Brake handle|Bremshebel|Levier frein|Palanca fr.|制动手柄|ブレーキ弁
Rijstand|Drive|Fahrt|Marche|Marcha|行驶|運転位置
Dyn. los|Dyn. off|E-Br. lösen|Frein él. off|Soltar din.|缓解电制动|電制動解除
Setup|Setup|Vorbereiten|Prépar.|Preparar|预备|準備
Rijtuig|Car|Wagen|Voiture|Coche|车厢|号車
Vergrend.|Interlock|Türsperre|Verrou|Bloqueo|联锁|戸閉
Op slot|Locked|Verriegelt|Verrouillé|Bloqueado|已锁定|施錠
Niet vast|Unlocked|Entriegelt|Déverrouillé|Sin bloquear|未锁定|未施錠
Deurcheck|Scan doors|Türprüfung|Vérif. portes|Ver puertas|检查车门|ドア確認
Deurmenu|Door menu|Türmenü|Menu portes|Menú puertas|车门菜单|ドアメニュー
Ververs|Refresh|Aktualis.|Actualiser|Actualizar|刷新|再確認
Bezig|Scanning|Prüfung|En cours|Revisando|检查中|確認中
Niet getest|Unchecked|Ungeprüft|Non vérifié|Sin revisar|未检查|未確認
Hold|Hold|Halten|Maintien|Mantener|保持|保持
Remsleutel|Brake key|Bremsschl.|Clé frein|Llave freno|制动钥匙|ブレーキ鍵
3 keer|3 times|3 Mal|3 fois|3 veces|3 次|3回
ATB aan|ATB on|ATB ein|ATB actif|ATB sí|开启ATB|ATB入
ATB kwit|ATB ack|ATB quitt.|Acquit. ATB|Conf. ATB|确认ATB|ATB確認
ATB uit|ATB off|ATB aus|ATB arrêt|ATB no|关闭ATB|ATB切
ATB vrij|ATB reset|ATB frei|Réarm. ATB|Rearm. ATB|解除ATB|ATB解除
AWS reset|AWS reset|AWS quitt.|Réarm. AWS|Rearm. AWS|重置AWS|AWS復帰
Aan|On|Ein|Marche|Sí|开|入
Alarmsein|Hazard|Warnsignal|Alerte|Alarma|警示灯|警戒灯
Alarm alle|Hazard all|Warn. alle|Alerte tous|Alarma todo|全灯警示|全灯警戒
Alarm merk|Haz. marker|Warn. Mark.|Alerte pos.|Alarma pos.|标志灯警示|標識灯警戒
Achter|Rear|Hinten|Arrière|Trasera|后部|後部
Achter L|Rear L|Hinten L|Arrière G|Tras. izq.|左后|後部左
Achter R|Rear R|Hinten R|Arrière D|Tras. der.|右后|後部右
Achter top|Rear top|Oben hi.|Ar. haut|Tras. sup.|后顶灯|後部上
Achteruit|Reverse|Rückwärts|Marche AR|Atrás|后退|後進
Afstand|Distance|Strecke|Distance|Distancia|距离|距離
Alert|Alert|Warnung|Alerte|Alerta|警报|警告
Alerter|Alerter|Wachsam|Veille|Vigilancia|警惕装置|警報装置
Amerika|USA|USA|États-Unis|EE. UU.|美国|アメリカ
Auto|Auto|Auto|Auto|Auto|自动|自動
Bak aan|Car on|Wagen ein|Voiture ON|Coche sí|车厢亮灯|客室点灯
Bak dim|Car dim|Wagen dim|Veilleuse|Tenue|车厢调暗|客室減光
Bak uit|Car off|Wagen aus|Voit. OFF|Coche no|车厢熄灯|客室消灯
Balkon|Vestibule|Einstieg|Plateforme|Vestíbulo|门厅|デッキ
Basis aan|Cab setup|Aufrüsten|Préparer|Preparar|启动准备|起動準備
Beeld|View|Ansicht|Vue|Vista|视角|視点
Befehl|Override|Befehl|Ordre|Rebase|越行|通過
Bel|Bell|Glocke|Cloche|Campana|铃|ベル
Bel reset|Bell reset|Rücksetzen|Réarm. son|Rearm. tim.|铃复位|ベル復帰
Bel test|Bell test|Klingeltest|Test son|Pr. timbre|试铃|ベル試験
Bestemming|Destination|Ziel|Destination|Destino|目的地|行先
Beveiliging|Safety|Zugsich.|Sécurité|Seguridad|安全系统|保安装置
Bevestig|Acknowledge|Quittieren|Acquitter|Confirmar|确认|確認
Bij deur|Door light|Türlicht|Porte|Luz puerta|门灯|ドア灯
Bijlicht|Ditch lights|Zusatzlicht|Feux aux.|Auxiliares|辅助灯|補助灯
Bijrijder|2nd seat|Beifahrer|Adjoint|Ayudante|副驾驶|助士席
Binnendeur|Inner door|Innentür|Porte int.|Puerta int.|内门|内扉
Blazer|Blower|Bläser|Souffleur|Soplador|鼓风机|送風機
Bord L|Board L|Tafel L|Tableau L|Panel L|L板灯|表示板L
Bord S|Board S|Tafel S|Tableau S|Panel S|S板灯|表示板S
Britannië|Britain|GB|G.-Bretagne|R. Unido|英国|イギリス
Bron|Source|Quelle|Source|Origen|来源|設定元
Buiten|External|Außen|Extérieur|Exterior|车外|車外
Buitendeur|Outer door|Außentür|Porte ext.|Puerta ext.|外门|外扉
Bureau|Desk|Pult|Pupitre|Pupitre|操纵台|運転台
Bureau L|Desk L|Pult L|Pupitre G|Pup. izq.|左台灯|左計器灯
Bureau R|Desk R|Pult R|Pupitre D|Pup. der.|右台灯|右計器灯
Cabine|Cab|Führerstand|Cabine|Cabina|驾驶室|運転室
Cabine L|Cab L|Fst. L|Cabine L|Cabina L|驾驶室L|運転室L
Cabine R|Cab R|Fst. R|Cabine D|Cabina D|驾驶室R|運転室R
Cabine S|Cab S|Fst. S|Cabine S|Cabina S|驾驶室S|運転室S
Cabine aan|Cab on|Licht ein|Cabine ON|Cabina sí|室灯开|室灯入
Cabine uit|Cab off|Licht aus|Cabine OFF|Cabina no|室灯关|室灯切
Cabine\nlicht|Cab\nlight|Führerstand\nLicht|Éclairage\ncabine|Luz de\ncabina|驾驶室灯|運転室灯
Camera’s|Cameras|Kameras|Caméras|Cámaras|摄像机|カメラ
Cilinders|Cylinders|Zylinder|Cylindres|Cilindros|汽缸|シリンダ
Comp. auto|Comp. auto|Komp. auto|Comp. auto|Comp. auto|自动空压机|圧縮機自動
Comp. hand|Manual|Komp. man.|Comp. man.|Comp. man.|手动空压机|圧縮機手動
Comp. uit|Comp. off|Komp. aus|Comp. arrêt|Comp. no|关闭空压机|圧縮機切
Compressor|Compressor|Kompressor|Compresseur|Compresor|空压机|圧縮機
Conducteur|Guard|Zugbegl.|Contrôleur|Revisor|列车员|車掌
Contact|Contact|Kontakt|Contact|Contacto|联络|連絡
Cursor|Cursor|Cursor|Curseur|Cursor|光标|カーソル
Dag|Day|Tag|Jour|Día|日间|昼間
Dag res.|Day spare|Tag Res.|Jour sec.|Día aux.|日间备用|昼間予備
Nacht res.|Night spare|Nacht Res.|Nuit sec.|Noche aux.|夜间备用|夜間予備
Deck|Deck|Deck|Deck|Deck|控制面板|デッキ
Deck uit|Quit deck|Beenden|Quitter|Cerrar|退出|終了
Demo|Demo|Demo|Démo|Demo|演示|デモ
Deur links|Left door|Tür links|Porte G|Puerta izq.|左门|左ドア
Deur rechts|Right door|Tür rechts|Porte D|Puerta der.|右门|右ドア
Dicht|Closed|Zu|Fermé|Cerrado|关闭|閉
Dienst|Service|Dienst|Service|Servicio|车次|運行
Dimmen|Dim|Dimmen|Atténuer|Atenuar|调暗|減光
Dimmer|Dimmer|Dimmer|Variateur|Regulador|调光|調光
Dimmer L|Dimmer L|Dimmer L|Var. G|Reg. izq.|左调光|左調光
Dimmer R|Dimmer R|Dimmer R|Var. D|Reg. der.|右调光|右調光
Dodeman|Vigilance|Sifa|Veille|Vigilancia|警惕装置|警戒装置
Dodeman\nknop|Vigilance\nbutton|Sifa\nTaster|Bouton\nveille|Botón\nvigilancia|警惕按钮|警戒ボタン
Druk|Press|Drücken|Appuyer|Pulsar|按下|押す
Duitsland|Germany|Deutschland|Allemagne|Alemania|德国|ドイツ
Dyn. rem|Dyn. brake|E-Bremse|Frein dyn.|Freno din.|动力制动|発電制動
EP-rem|EP brake|EP-Bremse|Frein EP|Freno EP|电空制动|電空制動
Eerst|First|Zuerst|D’abord|Primero|首先|最初
Ejector|Ejector|Ejektor|Éjecteur|Eyector|喷射器|エゼクタ
Ejector kl.|Small eject.|Kl. Ejektor|Petit éject.|Eyector peq.|小喷射器|小エゼクタ
Ejector gr.|Large eject.|Gr. Ejektor|Gr. éject.|Eyector gr.|大喷射器|大エゼクタ
Klep voor|Front damper|Luft vorn|Registre AV|Tiro del.|前风门|前ダンパ
Klep achter|Rear damper|Luft hinten|Registre AR|Tiro tras.|后风门|後ダンパ
Stoom vers|Live steam|Frischdampf|Vapeur vive|Vapor vivo|鲜蒸汽|生蒸気
Stoom uitl.|Exh. steam|Abdampf|Vapeur éch.|Vapor esc.|乏汽|排気
Water vers|Live water|Frischd. H₂O|Eau vive|Agua viva|鲜汽给水|生蒸気給水
Water uitl.|Exh. water|Abdampf H₂O|Eau éch.|Agua esc.|乏汽给水|排気給水
Fel + bij|High + aux|Fern + Zus.|Fort + aux.|Larga+aux.|强光和辅助|強＋補助
Fotomodus|Photo mode|Fotomodus|Photo|Foto|拍照|撮影
Front|Front|Front|Avant|Frontal|前灯|前照灯
Front beide|Both ends|Beide Enden|Deux bouts|Ambos lados|两端前灯|両端前照灯
Front dim|Low beam|Abblend.|Feux croisés|Luz corta|近光|下向き
Front fel|High beam|Fernlicht|Plein phare|Luz larga|远光|上向き
Frontsein|Headlights|Spitzenlicht|Feux avant|Faro|前照灯|前照灯
Gedimd|Dimmed|Gedimmt|Atténué|Atenuado|调暗|減光
Geen|None|Keine|Aucun|Ninguno|无|なし
Groot licht|High beam|Fernlicht|Pleins feux|Luz larga|远光灯|上向き
Groot dim|Dim high|Fern ged.|Route att.|Larga aten.|远光减弱|上向き減光
HS|Breaker|Hauptsch.|Disjonct.|Disyuntor|主断路器|主遮断器
HS dicht|Close CB|HS ein|Fermer DJ|Cerrar DJ|合闸|投入
HS open|Open CB|HS aus|Ouvrir DJ|Abrir DJ|分闸|開放
HUD opties|HUD options|HUD-Option|Options HUD|Opc. HUD|界面选项|HUD設定
HUD-opties|HUD options|HUD-Option|Options HUD|Opc. HUD|界面选项|HUD設定
Hand|Manual|Manuell|Manuel|Manual|手动|手動
Handle off|Handle off|Abziehen|Retrait|Extracción|取柄位|ハンドル抜取
Handrem|Handbrake|Handbremse|Frein main|Freno mano|手制动|手ブレーキ
Helder|Bright|Hell|Clair|Brillante|明亮|明
Helderder|Brighter|Heller|Plus clair|Más brillo|调亮|明るく
Herstart|Restart|Neustart|Relancer|Reiniciar|重新开始|再開
Herstel|Reset|Reset|Réarmer|Restablecer|复位|復帰
Herstellen|Restore|Zurücksetzen|Rétablir|Restaurar|恢复自动|自動復帰
Hoofdlucht|Main air|Hauptluft|Rés. princ.|Depósito|总风缸|元空気溜
Hoog|High|Hoch|Aigu|Agudo|高音|高音
Houd 1 sec|Hold 1 s|1 s halten|Tenir 1 s|Pulsar 1 s|按住1秒|1秒長押し
Houd 2 sec|Hold 2 s|2 s halten|Tenir 2 s|Pulsar 2 s|按住2秒|2秒長押し
Hulpcomp.|Aux. comp.|Hilfskomp.|Comp. aux.|Comp. aux.|辅助空压机|補助圧縮機
In|In|Ein|Inséré|Puesta|插入|挿入
In TSW|In TSW|In TSW|Dans TSW|En TSW|在TSW中|TSW内
Injectie|Injector|Injektor|Injecteur|Inyector|注水器|注水器
Instap|Boarding|Einstieg|Accès|Acceso|登车|乗降口
Instellen|Settings|Einstellen|Réglages|Ajustes|设置|設定
Int. traag|Long delay|Langsam|Int. lent|Int. lento|慢间歇|間欠遅
Int. snel|Short delay|Schnell|Int. rapide|Int. rápido|快间歇|間欠速
Interacties|Interact|Interaktion|Actions|Acciones|交互|操作
Interval|Intermittent|Intervall|Intermittent|Intermitente|间歇|間欠
Interval 1|Delay 1|Intervall 1|Interm. 1|Interm. 1|间歇1|間欠1
Interval 2|Delay 2|Intervall 2|Interm. 2|Interm. 2|间歇2|間欠2
Kaart|Map|Karte|Carte|Mapa|地图|地図
Kaartlamp|Map light|Kartenlicht|Lampe carte|Luz mapa|地图灯|地図灯
Kiezen|Select|Auswählen|Choisir|Elegir|选择|選択
Klep|Valve|Ventil|Vanne|Válvula|阀门|弁
Klik PIS|Click PIS|PIS klicken|Cliquer PIS|Pulsar PIS|点击PIS|PISを押す
Kompas|Compass|Kompass|Boussole|Brújula|指南针|方位磁針
Koppelen|Couple|Kuppeln|Atteler|Acoplar|连挂|連結
Laag|Low|Tief|Grave|Grave|低音|低音
Lamp|Lamp|Lampe|Lampe|Lámpara|灯|灯
Langzaam|Slow|Langsam|Lent|Lento|慢速|低速
Leeslamp|Reading|Leselicht|Liseuse|Lectura|阅读灯|読書灯
Leeslamp L|Read L|Lesen L|Liseuse G|Lectura izq.|左阅读灯|左読書灯
Leeslamp R|Read R|Lesen R|Liseuse D|Lectura der.|右阅读灯|右読書灯
Leessterkte|Brightness|Helligkeit|Luminosité|Brillo lectura|阅读亮度|読書灯調光
Letters|Letters|Buchstaben|Lettres|Letras|字母|文字
Licht|Lights|Licht|Éclairage|Luces|灯光|照明
Licht+lucht|Light + air|Licht+Luft|Lumière+air|Luz+aire|照明通风|照明換気
Lijnstroom|Line current|Fahrstrom|Courant|Corriente|线路电流|架線電流
Limiet|Limit|Limit|Limite|Límite|限速|制限
Links|Left|Links|Gauche|Izquierda|左|左
Beide|Both|Beide|Les deux|Ambas|两侧|両方
Stuursleutel|Control key|Steuerschl.|Clé commande|Llave mando|控制钥匙|制御キー
Stuurstroom|Control|Steuerstrom|Commande|Mando|控制电源|制御電源
Rijsleutel|Reverser key|Fahrschlüssel|Clé marche|Llave marcha|方向钥匙|逆転キー
Inter|Inter|Zwischenst.|Interméd.|Intermedio|中间位|中間
Afsluiten|Shutdown|Abschalten|Arrêt total|Apagado|关闭|遮断
Noodstand|Emer. notch|Notstellung|Cran urg.|Pos. emerg.|紧急位|非常位置
Dienstrem|Service|Betriebsbr.|Service|Servicio|常用制动|常用ブレーキ
Lap|Lap|Abschluss|Maintien|Retención|保压|保ち
EP max|EP max|EP max|EP maxi|EP máx.|EP 最大|EP 最大
Locrem|Loco brake|Lokbremse|Frein loco|Freno loco|单独制动|単弁
Treinrem|Train brake|Zugbremse|Frein train|Freno tren|列车制动|列車ブレーキ
Indirect|Indirect|Indirekt|Indirect|Indirecto|间接制动|間接ブレーキ
Los|Released|Gelöst|Desserré|Suelto|缓解|緩解
Losmaken|Uncouple|Abkuppeln|Dételer|Desacoplar|解挂|解放
Markering|Markers|Markierung|Repères|Marcadores|标记|マーカー
Maximum|Maximum|Maximum|Maximum|Máximo|最高|最高
Max|Max|Max|Max|Máx.|最大|最大
Melders|Indicators|Melder|Voyants|Testigos|指示灯|表示灯
Menu|Menu|Menü|Menu|Menú|菜单|メニュー
Merk achter|Rear marker|Mark. hi.|Marq. AR|Marca tras.|后标志灯|後部標識
Merk voor|Front marker|Mark. vorn|Marq. AV|Marca del.|前标志灯|前部標識
Merklicht|Markers|Markierlicht|Position|Posición|标志灯|標識灯
Meters|Gauges|Instrumente|Cadrans|Indicadores|仪表|計器
Metersterk.|Gauge dim|Instr. dim|Lum. cadran|Luz instr.|仪表亮度|計器調光
Midden|Centre|Mitte|Centre|Centro|中央|中央
Min. rem|Min brake|Min. Bremse|Frein mini|Freno mín.|最小制动|最小ブレーキ
Max. rem|Full service|Vollbrems.|Frein maxi|Freno máx.|最大常用制动|常用最大
Middel|Medium|Mittel|Moyen|Medio|中档|中
Motor|Engine|Motor|Moteur|Motor|发动机|エンジン
Nachtrit|Night|Nachtfahrt|Nuit|Noche|夜行|夜間
Nacht|Night|Nacht|Nuit|Noche|夜间|夜間
Nederland|Netherlands|Niederlande|Pays-Bas|Países Bajos|荷兰|オランダ
Neutraal|Neutral|Neutral|Neutre|Neutro|空档|中立
Niet inst.|No boarding|Nicht einst.|Sans voy.|No subir|请勿上车|回送
Noodrem|Emergency|Notbremse|Urgence|Emergencia|紧急制动|非常制動
Normaal|Normal|Normal|Normal|Normal|正常|通常
Nul|Idle|Null|Zéro|Cero|零位|切
Nummer|Number|Nummer|Numéro|Número|编号|番号
Omhoog|Up|Hoch|Monter|Subir|向上|上
Omlaag|Down|Runter|Descendre|Bajar|向下|下
Onbekend|Unknown|Unbekannt|Inconnu|Desconoc.|未知|不明
Ongebruikt|Unused|Unbelegt|Inutilisé|Sin uso|未使用|未使用
Ontkoppel\nkraan|Uncouple\nvalve|Trennventil|Vanne de\ndételage|Válvula de\ndesacople|解钩阀|解放弁
Oostenrijk|Austria|Österreich|Autriche|Austria|奥地利|オーストリア
Op|Up|Oben|Levée|Arriba|升起|上昇
Opdracht|Objective|Auftrag|Objectif|Objetivo|任务|目標
Open PIS|Open PIS|PIS öffnen|Ouvrir PIS|Abrir PIS|打开PIS|PISを開く
Opnieuw|Restart|Neustart|Rejouer|Reiniciar|重新开始|再開始
Opstart|Start-up|Aufrüsten|Démarrage|Arranque|启动|起動
Paneel|Panel|Tafel|Panneau|Panel|面板|パネル
Panto|Panto|Stromabn.|Panto|Pantógrafo|受电弓|パンタ
Panto neer|Panto down|Bügel ab|Baisser|Bajar panto|降弓|パンタ下
Panto op|Panto up|Bügel auf|Lever|Subir panto|升弓|パンタ上
Parkeer aan|Park brake|Feststellen|Serrer|Estacionar|停车制动|駐車制動
Parkeer los|Release|Lösen|Desserrer|Soltar|解除停车|駐車解除
Parkeren|Park|Parken|Garage|Estacionar|驻车|留置
Parkeer|Park|Parken|Repos|Reposo|归位|格納
Pauze|Pause|Pause|Pause|Pausa|暂停|一時停止
Pedaal|Pedal|Pedal|Pédale|Pedal|踏板|ペダル
Personeel|Crew|Personal|Personnel|Personal|乘务员|乗務員
Pomp|Pump|Pumpe|Pompe|Bomba|泵|ポンプ
Rechts|Right|Rechts|Droite|Derecha|右|右
Reinigen|Clean|Reinigen|Nettoyer|Limpiar|清洁|洗浄
Reiziger|Passenger|Fahrgast|Voyageur|Pasajero|乘客|乗客
Reizigers|Saloon|Fahrgäste|Voyageurs|Pasajeros|客室|客室
Rem|Brake|Bremse|Frein|Freno|制动|ブレーキ
Rem los|Release|Lösen|Desserrer|Soltar|缓解|緩解
Rem losser|Brake –|Bremse –|Frein –|Freno –|减弱制动|制動弱
Rem meer|Brake +|Bremse +|Frein +|Freno +|加强制动|制動強
Remcilinder|Brake cyl.|Bremszyl.|Cyl. frein|Cil. freno|制动缸|ブレーキ筒
Rempen|Brake pin|Sperrstift|Verrou|Pasador|制动锁销|ロックピン
Remproef|Brake test|Bremsprobe|Test frein|Prueba fr.|试闸|ブレーキ試験
Richting|Direction|Richtung|Sens|Sentido|方向|方向
Rijden|Drive|Fahren|Conduire|Conducir|驾驶|運転
Rijklaar|Ready|Fahrbereit|Prêt|Preparar|就绪|運転準備
Rol boven|Top blind|Rollo oben|Store haut|Cort. sup.|上帘|上日よけ
Rol links|Left blind|Rollo L|Store G|Cort. izq.|左帘|左日よけ
Rol rechts|Right blind|Rollo R|Store D|Cort. der.|右帘|右日よけ
Rol voor|Front blind|Rollo vorn|Store av.|Cort. del.|前帘|前日よけ
Rood|Red|Rot|Rouge|Rojo|红|赤
SNG extra|SNG extras|SNG extra|SNG plus|Más SNG|SNG附加|SNG詳細
Scherm|Display|Display|Écran|Pantalla|屏幕|画面
Scherm L|Blind L|Rollo L|Store G|Cort. izq.|左帘|左日よけ
Scherm M|Blind C|Rollo M|Store C|Cort. cent.|中帘|中央日よけ
Scherm R|Blind R|Rollo R|Store D|Cort. der.|右帘|右日よけ
Schoonmaak|Cleaning|Reinigung|Nettoyage|Limpieza|清洁|清掃
Score|Score|Punkte|Score|Puntos|得分|スコア
Sein|Signal|Signal|Signal|Señal|信号|信号
Sein achter|Rear light|Hinten|Feu AR|Luz trasera|后灯|後部灯
Sein dim|Dim signal|Gedimmt|Feu faible|Señal tenue|信号减光|信号減光
Sein direct|Direct light|Direktlicht|Feu direct|Luz directa|直接灯光|直接灯
Sein links|Left light|Links|Feu G|Luz izq.|左灯|左灯
Sein rechts|Right light|Rechts|Feu D|Luz der.|右灯|右灯
Sein voor|Headlight|Vorne|Feu AV|Faro|前灯|前照灯
Seinen|Headlights|Spitzenlicht|Feux|Faros|头灯|前照灯
Seinen uit|Lights off|Licht aus|Feux éteints|Apagar|熄灯|消灯
Seinpost|Signaller|Fdl rufen|Aiguilleur|Regulador|联系调度|指令連絡
Sifa kwit|Sifa ack|Sifa quitt.|Acquit. Sifa|Conf. Sifa|确认Sifa|Sifa確認
Sleutel|Master key|Schlüssel|Clé|Llave|主钥匙|マスコンキー
Sluiten|Close|Schließen|Fermer|Cerrar|关闭|閉じる
Sluitsein|Tail lights|Schluss|Feux AR|Cola|尾灯|尾灯
Snel|Fast|Schnell|Rapide|Rápido|快速|高速
Snelheid|Speed|Tempo|Vitesse|Velocidad|速度|速度
Spanning|Voltage|Spannung|Tension|Tensión|电压|電圧
Spot|Spotlight|Spot|Spot|Foco|聚光灯|スポット
Sta stil|Stop first|Anhalten|À l’arrêt|Detener|请先停车|停車時のみ
Stand|Position|Stufe|Position|Posición|档位|位置
Standen|Notches|Stufen|Crans|Puntos|档位|ノッチ
Stappen|Steps|Schritte|Pas|Pasos|分步|段階
Start TSW|Start TSW|TSW starten|Lancer TSW|Abrir TSW|启动TSW|TSW起動
Stations|Stations|Bahnhöfe|Gares|Estaciones|车站|駅
Stel|Unit|Einheit|Rame|Unidad|车组|編成
Sterkte|Intensity|Stärke|Intensité|Intensidad|亮度|明るさ
Suppression|Suppression|Unterdrück.|Inhibition|Supresión|抑制位|抑制
Stopplek|Stop point|Haltepunkt|Point arrêt|Parada|停车点|停車位置
Stroom|Current|Strom|Courant|Corriente|电流|電流
Stroomafn.|Pantograph|Stromabn.|Pantographe|Pantógrafo|受电弓|パンタグラフ
Techniek|Systems|Technik|Systèmes|Sistemas|系统|機器
Terug|Back|Zurück|Retour|Volver|返回|戻る
Toets|Key|Taste|Touche|Tecla|按键|キー
Topsein|Top light|Oben|Feu haut|Luz sup.|顶灯|上部灯
Tractie|Power|Zugkraft|Traction|Tracción|牵引|力行
Tractie laag|Low power|Wenig Kraft|Faible|Pot. baja|低牵引|弱め
Trap|Steps|Stufen|Marches|Escalones|踏步|ステップ
Treden|Steps|Stufen|Marches|Peldaños|踏步|ステップ
Trein aan|Lights on|Licht ein|Éclairer|Encender|客室灯开|客室灯入
Trein aan L|Lights L on|Licht L ein|L allumé|L sí|L灯开|L点灯
Trein aan S|Lights S on|Licht S ein|S allumé|S sí|S灯开|S点灯
Trein uit|Lights off|Licht aus|Éteindre|Apagar|客室灯关|客室灯切
Trein uit L|Lights L off|Licht L aus|L éteint|L no|L灯关|L消灯
Trein uit S|Lights S off|Licht S aus|S éteint|S no|S灯关|S消灯
Treindienst|Signaller|Fahrdienst|Régulation|Regulador|行车调度|指令
Treinen|Trains|Züge|Trains|Trenes|列车|列車
Treinleiding|Brake pipe|Hauptleitung|Conduite|Tubería|制动主管|ブレーキ管
Treinspan.|Train supply|Zugstrom|Alim. rame|Alim. tren|列车供电|列車電源
Treintype|Train type|Zugtyp|Type|Tipo tren|车型|車種
Tripcock|Tripcock|Fahrsperre|Tripcock|Tripcock|自动停车|打子装置
Tyfoon|Horn|Horn|Avertisseur|Bocina|鸣笛|警笛
Uit|Off|Aus|Arrêt|No|关|切
Uit/sluit|Off/tail|Aus/Schluss|Arrêt/AR|Apag./cola|关或尾灯|切・尾灯
Vertrek|Departure|Abfahrt|Départ|Salida|发车|発車
Verwarming|Heating|Heizung|Chauffage|Calefacción|暖气|暖房
Via toets|Keyboard|Tastatur|Clavier|Teclado|键盘|キーボード
Volg. cab|Next cab|Nächster Fst.|Cab. suiv.|Cab. sig.|下一驾驶室|次の運転室
Volgend|Next|Weiter|Suivant|Siguiente|下一个|次
Volgende|Next|Weiter|Suivant|Siguiente|下一个|次
Voor L|Front L|Vorne L|Avant G|Del. izq.|左前|前部左
Voor R|Front R|Vorne R|Avant D|Del. der.|右前|前部右
Voor top|Front top|Oben vorn|Avant haut|Del. sup.|前顶灯|前部上
Vooruit|Forward|Vorwärts|Avant|Adelante|前进|前進
Vorige|Previous|Zurück|Précédent|Anterior|上一个|前
Vorige cab|Prev. cab|Vorher. Fst.|Cab. préc.|Cab. ant.|上一驾驶室|前の運転室
Vrij|Free|Frei|Libre|Libre|解除|解除
Vrijgeven|Release|Befreien|Libérer|Liberar|解除|解除
Vullen|Charge|Füllen|Remplir|Llenar|充风|充気
Vuurdeur|Fire door|Feuertür|Foyer|Hogar|炉门|焚口戸
Wachsam|PZB ack|Wachsam|Vigilance|Vigilancia|警惕确认|PZB確認
Watertoev.|Water feed|Wasser|Eau|Agua|给水|給水
Wijzigen|Change|Ändern|Modifier|Cambiar|修改|変更
Wis|Erase|Löschen|Effacer|Borrar|删除|消去
Wissel|Toggle|Umschalten|Basculer|Alternar|切换|切替
Wissers|Wipers|Wischer|Essuie-glace|Limpias|雨刷|ワイパー
Wisser L|Wiper L|Wischer L|Essuie-gl. G|Limpia izq.|左雨刷|左ワイパー
Wisser R|Wiper R|Wischer R|Essuie-gl. D|Limpia der.|右雨刷|右ワイパー
Wit|White|Weiß|Blanc|Blanco|白|白
Zand|Sand|Sanden|Sablière|Arena|撒砂|砂まき
Zand voor|Front sand|Sand vorn|Sable AV|Arena del.|前部撒砂|前方砂まき
Zand achter|Rear sand|Sand hinten|Sable AR|Arena tras.|后部撒砂|後方砂まき
Zand uit|Sand off|Sand aus|Sable arrêt|Sin arena|停止撒砂|砂まき停止
Vasthouden|Hold down|Gedrückt halten|Maintenir|Mantener|按住|長押し
Wielslip|Slip/slide|Schlupf|Patinage|Patinaje|防滑|空転・滑走
Zoemer|Buzzer|Summer|Buzzer|Zumbador|蜂鸣器|ブザー
"""
