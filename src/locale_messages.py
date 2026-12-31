"""Visible app text, control feedback and status details in the i18n language order."""
ROWS=r"""
Geen API|No API|Keine API|Sans API|Sin API|无 API|API なし
TSW is verbonden. Kies een dienst en ga op de machinistenstoel zitten.|TSW connected. Choose a service and sit in the driver’s seat.|TSW verbunden. Wähle eine Fahrt und setze dich auf den Fahrersitz.|TSW connecté. Choisissez un service et installez-vous au poste de conduite.|TSW conectado. Elige un servicio y siéntate en el puesto de conducción.|已连接 TSW。请选择一个班次并坐到驾驶座上。|TSW に接続しました。運行を選択し、運転席に座ってください。
Wacht op de cabinegegevens. RailDeck probeert automatisch opnieuw te verbinden.|Waiting for cab data. RailDeck will reconnect automatically.|Warte auf Führerstandsdaten. RailDeck verbindet sich automatisch erneut.|En attente des données de cabine. RailDeck se reconnectera automatiquement.|Esperando datos de cabina. RailDeck volverá a conectarse automáticamente.|正在等待驾驶室数据。RailDeck 将自动重新连接。|運転台のデータを待機中です。RailDeck は自動で再接続します。
Gebruik Start TSW. Draait TSW al zonder verbinding? Herstart het spel met -HTTPAPI.|Select Start TSW. If the game is already running without a connection, restart it with -HTTPAPI.|Wähle TSW starten. Läuft das Spiel ohne Verbindung, starte es mit -HTTPAPI neu.|Choisissez Lancer TSW. Si le jeu reste déconnecté, redémarrez-le avec -HTTPAPI.|Elige Abrir TSW. Si el juego sigue sin conexión, reinícialo con -HTTPAPI.|选择“启动TSW”。如果游戏正在运行但未连接，请使用 -HTTPAPI 重新启动游戏。|「TSW起動」を選択します。ゲームが起動中で接続できない場合は -HTTPAPI を付けて再起動してください。
DEMO|DEMO|DEMO|DÉMO|DEMO|演示|デモ
AUTO|AUTO|AUTO|AUTO|AUTO|自动|自動
Auto TSW|Auto TSW|TSW Auto|Auto TSW|Auto TSW|自动 TSW|自動 TSW
Hoofdmenu|Main menu|Hauptmenü|Menu principal|Menú principal|主菜单|メインメニュー
Trein kiezen|Select a train|Zug wählen|Choisir un train|Elegir tren|选择列车|列車選択
Trein kiezen    /    Start een nieuwe demo|Select a train    /    Start a new demo|Zug wählen    /    Neue Demo starten|Choisir un train    /    Lancer une démo|Elegir tren    /    Iniciar otra demo|选择列车    /    开始新演示|列車選択    /    新しいデモを開始
Kies een rit in TSW 7|Select a service in TSW 7|Fahrt in TSW 7 auswählen|Choisissez un service dans TSW 7|Elige un servicio en TSW 7|请在 TSW 7 中选择车次|TSW 7 で運行する列車を選択
Schermmodus|On-screen mode|Bildschirmmodus|Mode écran|Modo en pantalla|屏幕模式|画面モード
XL verbonden|XL connected|XL verbunden|XL connecté|XL conectado|XL 已连接|XL 接続済み
Virtueel XL|Virtual XL|Virtuelles XL|XL virtuel|XL virtual|虚拟 XL|仮想 XL
Virtueel|Virtual|Virtuell|Virtuel|Virtual|虚拟|仮想
Verbonden|Connected|Verbunden|Connecté|Conectado|已连接|接続済み
Kalibreer|Calibrate|Kalibrieren|Calibrer|Calibrar|校准|調整
Gepauzeerd|Paused|Pausiert|En pause|En pausa|已暂停|一時停止中
Ingreep|Brake trip|Zwangsbr.|Freinage auto|Freno auto|强制制动|強制ブレーキ
Deuren open|Doors open|Türen offen|Portes ouvertes|Puertas abiertas|车门已开|ドア開
Bevestig de waarschuwing|Acknowledge the warning|Warnung quittieren|Acquittez l’alerte|Confirma el aviso|请确认警报|警告を確認してください
Onbekend type|Unknown type|Unbekannter Typ|Type inconnu|Tipo desconocido|未知车型|不明な車種
Basis|Basic|Basis|Base|Básico|基础|基本
Beveilig.|Safety|Sicherung|Sécurité|Seguridad|防护|保安装置
5 rijtuigen|5 cars|5 Wagen|5 voitures|5 coches|5 节车厢|5両編成
9 rijtuigen|9 cars|9 Wagen|9 voitures|9 coches|9 节车厢|9両編成
Controleer raildeck.log in|Check raildeck.log in|Siehe raildeck.log in|Consultez raildeck.log dans|Revisa raildeck.log en|请在以下目录中查看 raildeck.log|次のフォルダーの raildeck.log を確認してください
Kies bovenaan een land en klik op een trein. De demo start rijklaar. Auto TSW volgt het spel.|Choose a country at the top, then a train. The demo is ready to drive. Auto TSW follows the game.|Oben Land und Zug wählen. Die Demo startet fahrbereit. TSW Auto folgt dem Spiel.|En haut, choisissez un pays et un train. La démo est prête à rouler. Auto TSW suit le jeu.|Elige arriba un país y un tren. La demo empieza lista para salir. Auto TSW sigue el juego.|在上方选择国家，再点击列车。演示列车已准备好发车。自动 TSW 会跟随游戏。|上で国を選び、列車をクリック。デモはすぐに運転できます。自動 TSW はゲームと連動します。
Sleep de hendels rechts of houd Tractie + ingedrukt. Via Treinen wissel je van demo.|Drag the levers on the right or hold Power +. Select Trains to switch demos.|Rechts die Hebel ziehen oder Zugkraft + halten. Unter Züge die Demo wechseln.|Déplacez les leviers à droite ou maintenez Traction +. Changez de démo dans Trains.|Arrastra las palancas de la derecha o mantén pulsado Tracción +. Cambia de demo en Trenes.|拖动右侧手柄或按住“牵引 +”。在“列车”中切换演示。|右のレバーをドラッグするか「力行 +」を長押しします。「列車」でデモを変更できます。
De onderste rij blijft op dezelfde plek. Zet tractie op nul en los de rem om weer op te trekken.|The bottom row stays in place. To move off again, set power to idle and release the brake.|Die untere Reihe bleibt gleich. Zum Anfahren Zugkraft auf null stellen und Bremse lösen.|La rangée du bas reste fixe. Pour repartir, remettez la traction à zéro et desserrez le frein.|La fila inferior es fija. Para arrancar de nuevo, pon la tracción a cero y suelta el freno.|底行按键位置固定。再次起步前，请将牵引回零并缓解制动。|最下段の配置は固定です。再発進するには力行を切り、ブレーキを緩めます。
De extra lichtknoppen verschillen per cabine. In Auto verschijnen ze zodra TSW ze bevestigt.|Extra light controls vary by cab. In Auto they appear once TSW confirms them.|Zusätzliche Lichttasten hängen vom Führerstand ab. In Auto erscheinen sie nach Bestätigung durch TSW.|Les commandes d’éclairage varient selon la cabine. En mode Auto, elles s’affichent après validation par TSW.|Las luces extra varían según la cabina. En Auto aparecen cuando TSW las confirma.|各驾驶室的附加灯光按键不同。自动模式下，TSW 确认后才会显示。|追加の照明ボタンは運転室ごとに異なります。自動では TSW が確認すると表示されます。
In de demo oefen je met een vereenvoudigde beveiliging. Bij ingreep eerst stilstaan en vrijgeven.|The demo uses simplified train protection. After an intervention, stop fully before resetting.|Die Demo hat vereinfachte Zugsicherung. Nach Zwangsbremsung erst anhalten, dann freigeben.|La sécurité est simplifiée. En cas d’intervention, arrêtez le train avant de réarmer.|La demo simplifica la protección del tren. Tras una intervención, para antes de rearmar.|演示采用简化的列车防护系统。触发强制制动后，请先停稳，再解除。|デモの保安装置は簡易版です。作動したら完全に停車してから解除します。
Druk op een stand voor de gewenste tractie of remkracht.|Press a notch to set the power or braking force.|Stufe für die gewünschte Zug- oder Bremskraft drücken.|Choisissez un cran de traction ou de freinage.|Pulsa un punto para ajustar la tracción o el frenado.|按下相应档位，设置牵引力或制动力。|ノッチを押して力行やブレーキの強さを選びます。
Gebruik Basis aan bij stilstand om de oefentrein opnieuw in te stellen.|Press Cab setup while stopped to reset the practice train.|Im Stand Aufrüsten drücken, um den Übungszug zurückzusetzen.|À l’arrêt, appuyez sur Préparer pour réinitialiser le train d’exercice.|Con el tren parado, pulsa Preparar para reiniciar la práctica.|停车后按“启动准备”重置练习列车。|停車中に「起動準備」を押すと練習列車がリセットされます。
De oefentrein staat al klaar. Gebruik Rijklaar om bij stilstand de basisinstellingen terug te zetten.|The practice train is ready. Press Ready while stopped to restore the initial settings.|Der Übungszug ist bereit. Mit Fahrbereit im Stand die Grundeinstellungen wiederherstellen.|Le train est prêt. À l’arrêt, appuyez sur Prêt pour rétablir les réglages de départ.|El tren ya está listo. Pulsa Preparar con el tren parado para recuperar los ajustes iniciales.|练习列车已就绪。停车后按“就绪”可恢复初始设置。|練習列車は準備済みです。停車中に「運転準備」を押すと初期設定に戻ります。
Menu of Esc brengt je terug. De demo bedient alleen de oefentrein.|Press Menu or Esc to go back. The demo only controls the practice train.|Mit Menü oder Esc zurück. Die Demo steuert nur den Übungszug.|Menu ou Esc pour revenir. La démo commande uniquement le train d’exercice.|Pulsa Menú o Esc para volver. La demo solo controla el tren de prácticas.|按“菜单”或 Esc 返回。演示仅控制练习列车。|「メニュー」または Esc で戻ります。デモで操作できるのは練習列車だけです。
Gebruik de fysieke bediening met TSW op de voorgrond. De virtuele hendels volgen het spel.|Keep TSW in the foreground when using physical controls. The virtual levers follow the game.|Für die Hardwaresteuerung TSW im Vordergrund lassen. Die virtuellen Hebel folgen dem Spiel.|Gardez TSW au premier plan pour utiliser les commandes physiques. Les leviers virtuels suivent le jeu.|Deja TSW en primer plano para usar los mandos físicos. Las palancas virtuales siguen el juego.|使用实体控制器时，请让 TSW 保持在前台。虚拟手柄会随游戏同步。|実機コントローラーを使うときは TSW を最前面にします。仮想レバーはゲームと連動します。
Onbekend type. Basisbediening via standaardtoetsen. Controleer de indeling in TSW.|Unknown type. Basic controls use the default keys. Check the key bindings in TSW.|Unbekannter Typ. Grundfunktionen über Standardtasten. Belegung in TSW prüfen.|Type inconnu. Commandes de base par touches par défaut. Vérifiez les touches dans TSW.|Tipo desconocido. Los mandos básicos usan las teclas predeterminadas. Revísalas en TSW.|未知车型。基础控制使用默认按键。请在 TSW 中检查按键设置。|不明な車種です。基本操作には既定のキーを使います。TSW でキー割り当てを確認してください。
Geen rit|No service|Keine Fahrt|Pas de trajet|Sin servicio|未选车次|運行なし
Laden|Loading|Lädt|Chargement|Cargando|加载中|読込中
Actief|Active|Aktiv|Actif|Activo|已启用|作動中
Geen Steam|No Steam|Kein Steam|Sans Steam|Sin Steam|无 Steam|Steam なし
Niet beschikbaar|Unavailable|Nicht verfügbar|Indisponible|No disponible|不可用|使用不可
Controleer|Check|Prüfen|Vérifier|Comprobar|请检查|要確認
Nogmaals|Try again|Erneut|Réessayer|Reintentar|请重试|再試行
Open TSW|Open TSW|TSW öffnen|Ouvrir TSW|Abrir TSW|打开 TSW|TSW を開く
Geen cabine|No cab|Kein Führerstand|Pas de cabine|Sin cabina|无驾驶室|運転室なし
Geen actie|No action|Keine Aktion|Sans effet|Sin acción|未执行|操作なし
Geen km/h|No speed|Tempo fehlt|Vit. inconnue|Sin velocidad|无速度数据|速度不明
Check PIS|Check PIS|PIS prüfen|Vérifier PIS|Revisar PIS|检查 PIS|PIS 確認
Stop + N|Stop + N|Halt + N|Arrêt + N|Parar + N|停车 + N|停止 + N
Afgebroken|Aborted|Abbruch|Interrompu|Cancelado|已中止|中断
Offline|Offline|Offline|Hors ligne|Sin conexión|离线|オフライン
Kies rit|Pick service|Fahrt wählen|Choisir trajet|Elegir viaje|选择车次|運行選択
Verbinden|Connecting|Verbinden|Connexion|Conectando|连接中|接続中
Vertraagd|Delayed|Verzögert|Retard|Con retraso|延迟|遅延
Klaar|Ready|Bereit|Prêt|Listo|就绪|準備完了
Voeding|Supply|Versorgung|Alim.|Aliment.|供电|電源
Kies rijden|Set drive|Fahrt wählen|Mode marche|Elige marcha|选择行驶|運転を選択
Niet in|Isolated|Isoliert|Isolé|Aislado|已隔离|開放中
Stand-by|Standby|Bereit|Veille|En espera|待机|待機
Deuren|Doors|Türen|Portes|Puertas|车门|ドア
Open|Open|Offen|Ouvert|Abierto|已开|開
Geen voed.|No supply|Kein Strom|Sans alim.|Sin tensión|未供电|電源なし
Vast|Locked|Fest|Bloqué|Bloqueado|锁定|ロック
Baanvak|Line|Strecke|Ligne|Tramo|区间|区間
Neer|Down|Unten|Baissé|Bajado|降下|下げ
Lager|Reduced|Reduziert|Réduit|Reducido|降低|低減
Geblok.|Locked|Gesperrt|Bloqué|Bloqueado|已锁定|ロック
Geblokkeerd|Locked|Gesperrt|Bloqué|Bloqueado|已锁定|ロック
Stop|Stop|Halt|Arrêt|Parada|停车|停止
Naderen|Approach|Vorsicht|Avertiss.|Precaución|注意|注意
Met API|With API|Mit API|Avec API|Con API|带 API|API 有効
Verbinding|Connection|Verbindung|Connexion|Conexión|连接|接続
Nood|Emergency|Schnellbr.|Urgence|Emergencia|紧急|非常
Geen stand|No position|Unbekannt|Pos. inconnue|Sin posición|档位未知|位置不明
Combi|Combined|Kombihebel|Combiné|Combinado|一体手柄|ワンハンドル
Fel|Bright|Hell|Feux de route|Largas|远光|上向き
Verder|Resume|Weiter|Reprendre|Reanudar|继续|再開
Continu|Continuous|Dauer|Continu|Continuo|连续|連続
Int. lang|Long int.|Int. lang|Int. long|Int. largo|长间歇|間隔長
Int. kort|Short int.|Int. kurz|Int. court|Int. corto|短间歇|間隔短
Remmen|Brake now|Bremsen|Freiner|Frenar|请制动|ブレーキ
Bevestigd|Confirmed|Bestätigt|Confirmé|Confirmado|已确认|確認済み
Ontgrendel|Unlock|Entriegeln|Débloquer|Desbloquear|解锁|解除
Deur open|Door open|Tür offen|Porte ouverte|Puerta abierta|车门已开|ドア開
Rem vast|Brake on|Bremse an|Frein serré|Freno activo|制动中|制動中
Geen stroom|No power|Kein Strom|Sans courant|Sin corriente|无电源|電源なし
Eerst nul|Idle first|Erst Null|Zéro d’abord|Primero cero|先回零|まず切へ
Geen deuren|No doors|Keine Türen|Sans portes|Sin puertas|无车门|ドアなし
Camera|Camera|Kamera|Caméra|Cámara|相机|カメラ
Foto|Photo|Foto|Photo|Foto|照片|写真
Vak|Slot|Feld|Case|Casilla|格|枠
Rij|Row|Reihe|Ligne|Fila|行|行
Handmatig|Manual|Manuell|Manuel|Manual|手动|手動
Automatisch|Automatic|Automatisch|Automatique|Automático|自动|自動
Dan A – Z|Then A – Z|Dann A – Z|Puis A – Z|Luego A – Z|再选 A – Z|次は A – Z
Zoeken|Search|Suche|Recherche|Buscar|搜索|検索
Leeg veld|Empty field|Leeres Feld|Champ vide|Campo vacío|空白栏|空欄
Geen derde stel|No third unit|Keine 3. Einheit|Pas de 3e rame|Sin 3.ª unidad|无第 3 车组|第3編成なし
gekozen|selected|gewählt|sélectionnée|elegida|已选中|選択中
uit selectie|deselected|abgewählt|désélectionnée|desmarcada|已取消选择|選択解除
Kies een stel|Select unit|Einheit wählen|Choisir la rame|Elegir unidad|选择车组|編成を選択
Kies bestemming|Choose destination|Ziel wählen|Choisir un terminus|Elegir destino|选择终点站|行先を選択
Kies Wijzigen|Press Change|Ändern wählen|Choisir Modifier|Pulsa Cambiar|请按“修改”|「変更」を選択
Geannuleerd|Cancelled|Abgebrochen|Annulé|Cancelado|已取消|キャンセル
Niet instappen|Do not board|Nicht einsteigen|Ne pas monter|No subir|请勿上车|ご乗車できません
Geen bestemming|No destination|Kein Ziel|Sans destination|Sin destino|无终点站|行先なし
Geen treffers|No results|Keine Treffer|Aucun résultat|Sin resultados|无结果|該当なし
Knop zoeken|Find a control|Taste finden|Trouver une commande|Buscar un mando|查找控制键|操作を検索
Toon knop|Show key|Taste zeigen|Afficher la touche|Mostrar tecla|显示按键|キーを表示
Kolom|Column|Spalte|Colonne|Columna|列|列
De knop licht op zonder de bediening uit te voeren.|The key lights up without sending a command.|Die Taste leuchtet auf, ohne einen Befehl zu senden.|La touche s’allume sans envoyer de commande.|La tecla se ilumina sin enviar ninguna orden.|仅突出显示按键，不会发送指令。|キーの位置を示すだけで、操作は実行しません。
"""
