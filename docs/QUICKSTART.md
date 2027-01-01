# RailDeck quick start

[Home](../README.md) · [Find a train](TRAINS.md#find-a-train) · [Cab procedures](#cab-procedures) · [Troubleshooting](#troubleshooting)

## Install on Windows

Download the file ending in `Windows-x64-Setup.exe` from the [latest release](https://github.com/smokkelaar/RailDeck/releases/latest). To update, close RailDeck and install over the existing version. Open the installer, choose a language and follow the prompts.

On Windows 10 and 11 x64, RailDeck installs for your account in `%LOCALAPPDATA%\Programs\RailDeck`. No separate Python installation is needed. The Start menu offers **RailDeck Demo** and **RailDeck Auto**. The desktop shortcut opens Auto.

### Check your download

The current installer is unsigned. The SHA-256 file lets you compare the downloaded bytes with the published checksum. It cannot verify the publisher's identity.

Download the installer and its matching `.sha256` file from the same release. In File Explorer, open the download folder in PowerShell. Use the actual installer filename for your version.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $installer = 'RailDeck-0.1.7-Windows-x64-Setup.exe'
    $expected = ((Get-Content -LiteralPath "$installer.sha256" -Raw).Trim() -split '\s+')[0]
    $actual = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash
    if ($expected -notmatch '^[0-9a-f]{64}$' -or $actual -ne $expected) {
        throw 'Checksum mismatch. Stop and download again.'
    } else {
        'Checksum matches'
    }
}
```

## Try the demo

Open **RailDeck Demo** from the Windows Start menu. You only need a mouse. The Koploper is ready to drive.

1. Drag **Power** upwards on the right. Watch the speed on the second key.
2. Open **Drive** (F1) and press **Idle**, then drag **Train brake** upwards. Once stopped, press **Release** at C3 on the first Drive page. On the Koploper, the TSC-X button labelled **Release** resets ATB.
3. Choose **Trains**, a country and another train. **Restart** starts a fresh run.

The demo uses a fictional route and simplified train protection. Camera and HUD keys give feedback in the demo. They operate the game in Auto mode.

## Find the controls

In the RailDeck window, click **Search** or press **Ctrl+F**. Search by label, page or keyboard shortcut. Try **parking brake**, **direction** or **ATB** on the Koploper. Use ↑ and ↓ to see each result on the 32-key layout. Press **Enter** or click **Show key** to open its page and highlight the key for six seconds. Press **Esc** to close the search.

Search follows the active train and the controls available when you open it. Open it again after changing cabs. A result only locates a key. To operate a live train, return to TSW and use the physical controls.

Press **Menu** or **Esc** in RailDeck to return home. Open **Drive** for doors, direction and horn, **Lights** for cab and passenger lighting, **Safety** for the selected train's systems or **Gauges** for instrument readings.

Select **Language** in the window or **Menu → Deck → Language** on the XL. RailDeck remembers your choice. Install the corresponding Windows fonts for Chinese or Japanese if characters are missing.

## XL controls and print guides

Press **Menu** at A1 to see the train and start checklist. Each numbered shortcut opens a page. Check the actual cab before operating switches. A bar at the top marks navigation. Use columns F–H for menus. G4 and H4 cycle through sheets when a counter is shown. E1 is the emergency brake.

On **Drive**, row 2 controls traction and row 3 controls the train brake. A continuous range offers fine and coarse taps in percentage points. The centre key returns the lever to idle or release. Detented handles retain their available positions. A physical TSC-X axis takes over once it matches the cab. The corresponding deck buttons then become read-only until the axis is released or disconnected.

Select **Guide** in the desktop window to open a local printable snapshot in your current language. The guide embeds the same full-color key images as the deck, including train pictures and navigation bars. Select color printing to keep the visual cues. Use the print button to print on A4 or save as PDF. The maps use A1 for the top left key and H4 for the bottom right. Follow the button names in order. **Menu (A1) → Next (H4)** opens the second menu page. **Next (H4) ×2** means press Next twice. The sample booklets use a simulated TSW cab and a separate demo section. Generate a fresh guide in the app to reflect the actual cab and controller.

## Connect your hardware

**Stream Deck XL (2022)** — Connect the 32-key XL by USB and look for **XL connected**. Use **Deck** to set brightness. Hold **Quit deck** for two seconds to close RailDeck.

The XL updates one key at a time. If you press a key while its function is changing, RailDeck can ignore the press. Wait for the new label, release the key and press again.

If **Virtual XL** stays on screen, close other apps using the deck and reconnect it. RailDeck looks for USB ID `VID_0FD9&PID_008F`. To check yours in Windows Device Manager, open the device’s **Properties → Details** and select **Hardware Ids**.

**TSC-X** — Click **Calibrate**, select the correct controller and assign each lever an axis. Click **Min** at rest and **Max** at full travel. Click **Learn**, then press a physical button. Select **Enable TSC-X** and **Save**. Remove duplicate assignments in other controller software.

Match each lever to its displayed position before taking over, including after a train change. For trains with a combined handle, braking takes priority. Release the brake and return **Power** to zero before applying power again. The third lever requires a separate locomotive brake with position feedback.

After reconnecting the TSC-X, match the levers again and release any held buttons. If TSW responds slowly, check the cab indicators. RailDeck can keep a request for idle or stronger braking while the lever remains in position. It discards delayed requests to add power or reduce braking.

Without position feedback, a combined handle uses keyboard steps. Moving a lever back towards idle can only undo steps requested since the TSC-X took control. Check the in-game handle after connecting, switching windows, changing cabs or using the XL. Correct it in the cab or with the XL’s **+** and **−** keys. On the Arrow III, the power axis requires an inserted control plug and a confirmed direction.

RailDeck lets you assign three physical TSC-X levers and 15 button functions. To drive without an XL, you can assign **Master key**, **Forward**, **Neutral / off** and **Reverse**. These four buttons start unassigned. Use one at a time with the train stopped and power at idle. The centre position is Off in some cabs. If a train only supports stepping through directions with the keyboard, use the selector in the TSW cab. The physical button will stay inactive.

The virtual TSC-X has 11 buttons. It works in Demo and shows **VIEW ONLY** in Auto. On the virtual XL, practise direction changes under **Drive** and use **Start-up** for the master key.

## Drive in TSW

Open **RailDeck Auto** or select **Auto TSW**. **Start TSW** works with the Steam edition only and launches the game with `-HTTPAPI`. If you start the game separately, add `-HTTPAPI` in the game's Steam launch options and restart it.

At **Pick service**, choose a run and sit in the driver's seat. RailDeck follows the active train. Keep TSW in the foreground and use your physical controls. Virtual levers display available readings.

On Drive, a grey **Keyboard** key is an indicator. Press **+** or **−** marked **Key** or **Combined** to change power or braking one step at a time. These buttons use TSW’s default shortcuts. The physical lever and the cab handle can then be in different positions.

## Cab procedures

### Emergency braking in TSW

The red key sends an emergency brake request to the active simulator cab. Check the TSW indicators and brake gauges. If the game is paused, out of focus or disconnected, the request may not reach the cab.

- **Valve** on BR 143, BR 111 and 766 cabs means RailDeck can read the dedicated emergency valve. Repeated presses keep it applied. To reset it after a stop, set power to idle, select full service braking and choose **Safety → Reset**. Check the brake pressure before driving again.
- On the **Koploper**, RailDeck first tries the direct brake control.
- Other cabs use the default **Backspace** shortcut. The game may treat it as a momentary button. Watch the in-game response.

When the brake handle itself is in the emergency notch, look at the three brake keys on **Drive**. On the Class 323, BR 111, BR 146 and 766, for example, they show **Emergency**. Only **Brake –** can move that handle back to full service. **Release**, **Brake +**, the preset keys and controller axes cannot take it out of emergency. Check the handle and any separate emergency valve before releasing the brakes.

### Class 220 Voyager

1. Stop with power at zero. If the direction selector is off and the key is out, select **Start-up → Full service → Master key**.
2. Select **Min brake**. This train needs the 20% brake position for direction changes.
3. Choose **Drive → Neutral**, then **Forward** or **Reverse**. Check the arrow on the HUD before selecting **Release** and applying power.
4. To shut down at a standstill, select **Min brake → Neutral**, then **Start-up → Direction (Off) → Full service → Master key**.

In the demo the key is already in and the selector starts in forward. Try shutting down first, then practise starting again. The **Headlights** selector cycles through the eight light settings. The buzzer and AWS reset use separate cab contacts.

### NS Koploper

Stop, set power to **Idle** and select **Neutral**. In Auto, hold **Cab setup** for one second. Use **ATB on** and check the active indication. If the brake lever is locked, use **Brake pin**. Select a direction before applying power. In Demo, a single press of **Cab setup** resets the stationary practice train.

Check brake pressure after releasing from brake step 7. If the handle stops at step 6, RailDeck checks that the brake pin is released and retries once. The signaller button uses a direct cab contact on the Koploper and opens the interaction menu on other trains.

### NS SNG

Select **Start-up → Master key** and **Safety → ATB on**. Check the active indication. The door keys follow the feedback from each side. If the combined handle sticks at the transition into braking, RailDeck checks the reported position and retries the requested move once.

Stop and go to **Menu → SNG extras** to apply or release the parking brake. The highlighted key follows the valve and brake force. **…** means the brake is changing state. If neither key lights up, check the cab.

### SNG destination display

**Demo** — Choose **Menu → Destination → Unit 1 → Change**. The letter page opens automatically. Choose **Z → Stations → Zwolle**. Unit 1 stays selected when the list reopens. Press **Restore** to return to Groningen. Pressing **Unit 1** again would cancel the selection.

**Auto** — Follow the display in the TSW cab.

1. Stop. In TSW open the **left-hand destination display** in its enlarged view. From the normal driving view, press **1**, then **Left** three times. Click the display to enlarge it. Use the right mouse button for the cursor if needed.
2. Open **Menu → Destination** on the deck. Check the display visually. TSW reports whether a digital display is open but cannot identify which one.
3. Select the unit and confirm the yellow highlight in the cab. Press **Change → A – Z** and choose a first letter.
4. Under **Stations**, select the corresponding screen position. Count left to right, six per row. For example, check position **2** under **Z** for Zwolle. Verify the destination on the train.
5. Press **Back** on **Stations** to return to the unit list. Select the unit if it is no longer highlighted and press **Restore** to return to the timetable. **Source** shows the manual or automatic setting reported for the current cab.

TSW provides no writable station-name field. Each action sends one targeted mouse click to the game. Keep the mouse still. The positions were calibrated with two coupled units. Check the actual layout on other formations, aspect ratios and game versions. Demo uses a practice list and sends no clicks to TSW.

### Germany and Austria

- **766 TTC passenger lights** — The highlighted key on **Lights** shows the setting reported by the driving trailer. A local setting of 0%, 50% or 100% applies to that car. Use the train-wide on or off key to return it to the formation setting.
- **BR 146 TTC power** — **Min** produces no tractive effort. After releasing both brakes, wait for the brake cylinder pressure to drop and the traction lock to clear. From **Idle**, the first **Power +** moves to Min. Check the lever in the cab before pressing again. A preset can also stop at Min if the brake is still applied or feedback arrives late. Check the actual setting before giving another command.
- **DB 766 and 766 TTC** — At a standstill with power at idle, choose **Start-up → Full service** and check **Brake key**. Turn it on if needed. The **Master key** inserts the separate reverser handle. Select a direction, check the brake gauges and release to Running before applying power. The brake key starts on in Demo.
- **BR 146.2 and 185** — At a standstill, apply the service brake. Use **Systems → Park brake** or **Release** when the cab offers both contacts. The indication uses valve position and cylinder force. Wait for the brake to settle. Traction may still be locked for another reason.
- **Electric brake** — On the BR 146.2, 185 and 766, look under **Systems**. The two **Dyn. brake** keys change the electric brake by one notch. **Dyn. off** releases it separately. The service brake can already be in Running with the electric brake still applied. Check both indications before setting off.
- **BR 146.2 departure** — With the service brake applied and power off, check that the parking brake is released. Select **Dyn. off** and check its indication. When ready to move, release the train brake and allow time for the pressure to settle. On an RE 50 test, the train needed about 22 seconds before power was applied. Watch the actual gauges. The menu indicators open the corresponding brake controls without moving either lever.
- **BR 143 and 111** — With power off and the train stopped, use **Start-up → Full service** and check both keys. The BR 143 speed selector chooses a target speed. On the BR 111, hold a power key to run up or down. Release the key for Hold, then select **Idle** for Off.
- **BR 111 brake release** — The handle can reach Running while the valve still applies the brake. **Release** checks the valve demand and makes one small correction within the Running position if needed. Let the brake pipe refill and check the cylinder pressure in TSW before applying power.
- **BR 425** — Move the selector from Out to Neutral with **Start-up → Master key**. Choose forward or reverse under **Drive**. Check the zero indication before coasting. RailDeck checks for intermediate detents on the way to zero and during a full service brake command.
- **ÖBB 4024** — Stop with full service braking. Insert **Master key** and check **Enable cab**. If the HUD still shows an inactive cab, keep the direction selector at Off, operate **Enable cab** and check the key again. A switch movement can remove the key. Once active, choose **Drive → Forward**. Select **Start-up → Brake handle → Drive** and check the parking brake under **Systems**. Select the platform side under **Drive** and press it again to lock the doors. Check the doors in TSW before moving. [Semmeringbahn guide](https://support.dovetailgames.com/hc/en-us/articles/28572793263250-Semmeringbahn-Gameplay-Guide)
- **ICE 3M, ICE T and Talent 2** — Where direct direction selection is available, the centre position is off on the ICE and neutral on the Talent 2. Selecting **Idle** on the ICE checks that the power handle moved past Min.
- **ÖBB 1116 Taurus** — Stop, set power to idle and insert the reverser with **Start-up → Master key**. Choose neutral and then a direction under **Drive**. Check both train and electric brake positions. The first power step is **Min**. The next step calls for 10% power. To remove the handle, choose **Start-up → Direction** and confirm **Off** first.
- **PZB and Sifa** — A switch indication confirms the switch position only. Check the corresponding system in the cab. Hold spring-loaded controls as long as needed.

### BR 294

The right and left desks have separate controls. This procedure was checked on the right desk in the Dresden – Leipzig light engine service from Weißig.

For **Panel**, **Engine**, **Indirect** and brake selection, stop with the controller at **Brake** (Hold) or **Release** (P−). Apply the handbrake or check for at least 1 bar in the brake cylinder. **Indirect** requires both, plus the reservoir pressure in step 4.

1. Select **Notches**. Check **L** or **R** on **Panel**, then hold it until the corresponding control stand is active. The seat alone cannot tell you whether the desk is unlocked.
2. Select the direction under **Drive**. Wait for the direction arrow in the cab. The gearbox takes about three seconds to change over.
3. If the engine has stopped automatically, hold **Engine** at a standstill with the brake applied. On the test service, a short press moved the switch without restarting the engine. A ten-second hold followed by release restarted it. Wait for the engine indication.
4. With the handbrake applied, at least 1 bar in the brake cylinder and main reservoir pressure above 5 bar, press **Indirect** (Normal) to open the indirect brake valve. Watch the brake pipe refill.
5. Select **Loco brake** or **Train brake**. The green key follows the actual brake selection after the switch springs back to centre.

When ready to move, check the locomotive and the signal in TSW. On **Notches**, if **Brake** (Hold) is selected, press **Release** (P−) first. Select **Power** (Hold), then hold **Power +** to increase power. Let go to hold the setting. **Release** reduces power and releases the brake. See the [BR 294 introduction](https://tswdb.net/scenario/226/br-294-introduction) for the full in-game procedure.

### Class 150/2, 153 and 802 doors

On **Drive**, left and right refer to the view from the driver's seat. On the Class 153, RailDeck checks for the large (L) or small (S) desk. In the short cab it reverses both the release buttons and the door indicators. Stop at the platform before releasing a side. The Class 150/2 and 153 use a common **Close** action. On the Class 802, use **Close** on the open side.

Some services start with doors already open. If the boarding prompt stays on screen, check the side in TSW's **Tab** menu. **Cab** also has the game's default door shortcuts **Y** and **U**. The conductor may close the doors.

If the front car looks closed but **Interlock** still shows **Unlocked**, choose **Menu → Doors → Scan doors** at a standstill. The interlock indicator shows the live state. Below it, one key per car shows the last scan in TSW formation order. **Open ×1** means one open door was detected on that car. **Unknown** means a reading was missing or a door was moving. Select **Refresh** for another scan. Check the interlock in the cab before departing.

The scan checks up to 16 cars, including the driving car and the last car. It takes several seconds. A car can face the other way in a coupled train, so these keys show counts without assigning a platform side. The scan stops when you leave this page or start moving. In Demo, **Doors** shows the two sides of the simulated cab.

On service 1A84 in Plymouth, two five-car units were coupled. Closing the doors in the cab left a door on car 10 open. The example below recreates those readings. **Door menu** opens TSW's **Tab** menu when the leading car is closed and the train is still unlocked. Check the platform side and the conductor's instructions.

![Class 802 door page. The driving car is closed and car 10 still has an open door.](assets/doors-en.png)

### UK reminder button

On the Class 150/2, 153, 220, 323 and 802, **Safety → DRA** shows the driver's reminder appliance when TSW provides a reading. Red means it is set. Use the direct button only at a standstill and check the cab before resetting it. The button leaves the isolation switch alone.

### London Underground 1972 stock

At a standstill, open **Start-up**. Enable **Control key**, **Control** and **Reverser key**. Select **Inter** and operate the vigilance button. From **Shutdown**, move through **Emer. notch → Service → Lap → EP max** to reach the normal brake range. Check each position in the cab. The physical axis is unavailable in special positions.

Choose **Forward** and check the cab before releasing the brakes. A full EP brake application can stop at the first notch. RailDeck checks the reported position and repeats the request only if the handle moves toward the selected notch. Check that the cab reaches **4** for maximum EP braking.

### Class 66 and Class 323 at the Training Center

- **Class 66** — Hold **Brake +** to apply pressure or **Brake –** to release it. Lift your finger to return the switch to **Hold** before pressing the other key. **Hold** is the position of the switch. Check the brake pipe and cylinder pressures on **Gauges** and in the cab. A short tap can move the switch without noticeably changing the braking force.
- **Class 66 parking brake** — The menu shows the parking brake position reported by the locomotive. An ellipsis indicates an intermediate position. Open **Systems** to see both parking brake buttons. In a stationary test the parking brake applied and released, but short movements of the train brake switch did not release cylinder pressure. A driving test is still pending.
- **Class 323** — Check the master key and the direction selector. Off and Neutral are separate positions. The combined handle has four power steps and three service brake steps. The cylinder reading on **Gauges** comes from the first brake cylinder.

### Stanier 8F at the Training Center

Use the regulator and vacuum brake on **Drive**. For the other controls, check which tasks the fireman is handling in TSW before changing a setting.

- The TSC-X wiper button is inactive on this locomotive. Use the direction keys on **Drive** to turn the wheel.
- To set the reverser, stop, close the regulator and fully apply both the steam brake and the combined vacuum brake. In the demo, use the highest service brake step. On **Drive**, select **Neutral** before changing direction. The forward and reverse keys wind the wheel to +75% and −75%. The two direction steps adjust cut-off by about five percentage points. Let the wheel settle before the next tap. The first step may read 6% in the cab.
- On **Safety**, hold the front or rear sand key and release it to return the lever to centre. The off key also centres the lever.
- **Start-up** has a pair of keys for each ejector and for each damper. The front and rear dampers have five positions, including fully open and fully closed.
- **Systems** puts the steam and water controls for each injector in separate pairs. Use the first two pairs after the blower for steam and the last two for water. In each group the live steam injector comes first, then the exhaust steam injector.
- Both pages have the cylinder cocks, firebox door and blower in the same positions. Each tap moves one control. If the fireman or another input moves the valve, check its new reading before tapping again.
- With the automatic fireman active, the firebox door and dampers may move back. In the training run the blower reading was visible, but changes from RailDeck could not be confirmed.

The percentage shows the valve position. Check steam pressure and the water level in the cab. The [live test table](TESTING.md) lists which controls have returned matching readings in TSW.

### United States

On the **MBTA CTC-3, HSP46, F40PH-3C** and **NJT Arrow III**, start in the lead cab at a standstill with power at idle and the automatic brake in full **Service**. Open **Start-up** and check **Brake cut-in**, **Engine run** and **Gen. field**. The Arrow also has **Traction**. On the HSP46, check **Control**. On the F40PH-3C, **Ctrl & pump** is the combined control and fuel pump switch.

Where TSW exposes these switches, each yellow key enables one circuit. A green key shows that the switch is on. Check pressure in **Gauges** and verify the corresponding cab switch before departure. The key colours do not show whether the brakes have released.

On the **MBTA CTC-5**, stop with power at idle and move the brake handle from **Handle Off** to full **Service**. If **Brake cut-in** is yellow under **Start-up**, press and release it. Wait for the key to turn green. The key follows the brake valve in TSW, so the button can spring back while the valve remains active.

On the **HSP46** and **F40PH-3C**, **Systems** has two parking brake buttons. On HSP46 service P509 the Operations display showed red when applied and green when released. RailDeck checks both the valve and the force on the parking brake cylinder. An ellipsis means the two readings do not yet agree.

The HSP46 can show **In** on **Start-up → Master key** while TSW still locks its reverser. Check **Drive** for **Locked**. In the P509 test, the direction stayed at neutral with the train brake both applied and released. See the [test report](TESTING.md#united-states) for current coverage.

On US trains with a direct **Bell** key, check the current state on **Drive**, **Cab** or **Systems**. The same key turns the exterior bell on and off. Some cabs start the bell when you sound the horn. On the F40PH-3C **Horn** and **Sequence** are available under **Cab**. On the HSP46 they are also available under **Drive**.

The bell indication follows the cab’s latched output. On the ALP-46 the button springs back to rest even while the bell is ringing. If the key says **Check**, look at **Bell** on the locomotive display before pressing it again.

- **Shared power and dynamic brake handle** — On the NJT ALP-46, ALP-45DP, Multi-Level, CSX AC4400CW and Tri-Rail cab cars, move to idle before choosing **Systems → Dyn. brake +**. Step through **Setup** where shown. Check each position on the handle. Select **Dyn. off**, verify idle and return the physical power lever to idle before taking power. The train brake uses a separate lever.
- **Automatic brakes** — If the handle is in Handle off, select **Service** at a standstill to return to the normal axis range. Suppression and Handle off have separate controls where supported.
- **CSX GP38-2, SD40-2 and AC4400CW** — Use these start-up controls only in the leading locomotive. At a standstill, set power to idle, the automatic brake to full **Service** and the independent brake to full. **Start-up → Brake cut-in** selects **Freight** on the GP38-2 and SD40-2, or **Lead** on the AC4400CW. **MU-2A** selects **Lead**. Set up any trailing locomotives in their own cabs. All three locomotives and the Training Center SD40-2 have **Engine run** and **Gen. field**. Use **Control** on the AC4400CW or **Ctrl & pump** on the GP38-2 and SD40-2. Check brake cylinder and brake pipe pressure in TSW before releasing either brake.
- **NJT ALP-46, ALP-45DP and Multi-Level** — The lever chooses a valve position. Brake pressure depends on how long you hold that position. Clear dynamic braking before taking power on a shared handle.
- **NJT ALP-45DP** — With the locomotive stopped, insert the handle, select neutral and set power to idle. Apply full service and full independent brake. If **Start-up → Brake cut-in** is yellow, press and release the key. It turns green when the locomotive reports the valve is cut in. Keep the independent brake applied while you check that the brake pipe charges when the train brake is released.
- **NJT Multi-Level** — Check **Brake cut-in**, **Engine run** and **Gen. field** under **Start-up**. The keys require a stopped train, idle power and the full **Service** position. Check each indication in the lead cab.
- **Tri-Rail Rotem and Palm Cloud** — In the lead cab, stop with power at idle, direction in neutral and full service applied. On **Start-up**, select **Cab setup** before using the control switches. Check **Brake cut-in**, **Engine run**, **Gen. field** and **Pump**. Insert the handle in neutral. If **Drive** shows a locked direction key, check the handle and the cab in TSW. RailDeck checks that the selector is enabled before it sends a direction.
  - Select a direction before moving the dynamic brake from Idle to Setup. You can still return to Idle in neutral.
  - If P1 appears in the cab but the train stays still, return to idle, apply the brake and check **Cab setup** in neutral. In Training Center tests with a trailing HSP46, both cab cars moved after enabling this switch. Before setup, the Palm Cloud handle showed P1 while the locomotive reported zero tractive effort.
  - **Try it offline.** The demo starts ready to drive. To practise preparing the cab, stop at idle, use **Brake +** to reach full service, then select **Start-up → Practice**. The exercise selects neutral and switches off five contacts. Select **Cab setup → Pump → Gen. field → Engine run → Brake cut-in**. All five keys should be green. Select **Drive → Forward**, release the brake and add power. Choose **Ready** at a standstill to reset the demo.
- **NJT Arrow III** — Direction and power share a handle. At neutral, use **Start-up → Master key** to insert the operating plug. Select direction under **Drive** at a standstill. Return to idle and then neutral before changing direction.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Offline or no speed | Restart TSW with `-HTTPAPI`, sit in a supported train, select Auto and check the active cab. A gauge can be blank if the train omits that value. |
| Speed updates but no controls respond | Keep TSW in the foreground. RailDeck checks that the game path contains `Train Sim World 7` and ends in `\TS2Prototype\Binaries\Win64\TrainSimWorld.exe`. |
| Key has no visible effect | Keep the game in the foreground. Check the default bindings, the cab interlocks and whether the control requires a standstill. |
| TSC-X missing | Press **Win + R**, run `joy.cpl` and check the axes and buttons in Windows. In **Calibrate**, click **Refresh** and select the device by name. RailDeck checks the first 16 Windows joystick slots and reads up to six axes and buttons 1–32. |
| Physical lever stays inactive | Check calibration and match the lever to its cab position. Cancel conflicting controller mappings and check for a special brake position. |
| Hardware stays unavailable after a screen-only demo | Close RailDeck completely and start it again without `--screen`. Opening another shortcut while RailDeck is running reuses the same window. |

[Report a control problem](https://github.com/smokkelaar/RailDeck/issues/new?template=control_bug.yml) with the route, train, service and active cab. Keep your local API key private.

## Remove RailDeck

Close RailDeck and uninstall it through Windows Settings under **Apps**. Calibration and language preferences remain in `%LOCALAPPDATA%\RailDeck`.
