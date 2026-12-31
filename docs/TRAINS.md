# RailDeck train guide

[RailDeck](../README.md) · [Quick start](QUICKSTART.md) · [Control guide](#control-guide) · [Route index](#route-index) · [Live tests](TESTING.md)

**46 train profiles** · **77 cab classes** · **5 countries**

In **Demo**, choose **Trains → country → train**. Look for the bold deck name below each heading. In **Auto TSW**, sit in the driving seat and RailDeck selects the matching profile. Demo includes every profile. Live driving requires the corresponding Train Sim World 7 content.

## Find a train

| Country | Profiles | Browse by type |
|---|---:|---|
| [Netherlands](#netherlands) | 2 | [Electric multiple units](#nl-electric-multiple-units) |
| [Germany](#germany) | 14 | [Electric multiple units](#de-electric-multiple-units) · [Electric locomotives](#de-electric-locomotives) · [Diesel locomotives](#de-diesel-locomotives) · [Driving trailers and cab cars](#de-driving-trailers-and-cab-cars) |
| [Austria](#austria) | 2 | [Electric multiple units](#at-electric-multiple-units) · [Electric locomotives](#at-electric-locomotives) |
| [Great Britain](#great-britain) | 11 | [Electric multiple units](#gb-electric-multiple-units) · [Diesel multiple units](#gb-diesel-multiple-units) · [Bi-mode multiple units](#gb-bi-mode-multiple-units) · [Underground trains](#gb-underground-trains) · [Diesel locomotives](#gb-diesel-locomotives) · [Steam locomotives](#gb-steam-locomotives) |
| [United States](#united-states) | 17 | [Electric multiple units](#us-electric-multiple-units) · [Electric locomotives](#us-electric-locomotives) · [Dual-mode locomotives](#us-dual-mode-locomotives) · [Diesel locomotives](#us-diesel-locomotives) · [Driving trailers and cab cars](#us-driving-trailers-and-cab-cars) |

**Training Center (TTC)** — [766 TTC](#train-dabpbzfa-766-ttc) · [146 TTC](#train-br-146-2-ttc) · [323 TTC](#train-class-323-ttc) · [66 TTC](#train-class-66-ttc) · [8F TTC](#train-stanier-8f-ttc) · [SD40 TTC](#train-sd40-2-ttc)

Use the [route and content pack index](#route-index) if several trains have similar names. A cab class is a vehicle type RailDeck can recognise. A train with two different end cars can have two cab classes under one profile. **YN2** and **YN3b** distinguish the CSX versions that share a deck name.

## Control guide

| In this guide | What to expect in TSW |
|---|---|
| **Direct** | RailDeck has a mapping for that cab control through the TSW HTTP API. The active cab, writable controls and returned values determine what is available. |
| **Direct lights** | Open **Lights** for these cab-specific controls. Some are momentary buttons. A switch position alone cannot tell you whether the lamp has power. |
| **Shortcuts** | These buttons send TSW’s default game keys. Keep the game in the foreground. Reassigned keys and differences between cabs can change the result. |
| **Combined power and brake** | Power and braking share one cab handle. On a TSC-X, release the brake and bring the power lever back to idle before taking power. |
| **Safety** | The system name identifies the profile. A mapped switch or acknowledgement confirms only that individual command. Check the system indication in the cab. |

The entries list the main driving controls and selected shortcuts. When a grey key on the bottom row shows **Keyboard**, press **+** or **−** marked **Key** or **Combined** to change power or braking one step at a time. The physical lever can then differ from the position in TSW. Some locomotives need the active end to be identified before the controls appear. The catalogue describes intended mappings. Live behaviour can vary by route, vehicle version and cab.

### Common shortcuts

RailDeck sends the physical key positions on a US QWERTY keyboard. Changing the display language leaves those positions unchanged. On QWERTZ or AZERTY, check the TSW bindings for the positions marked Y and U on QWERTY, and the two keys to the right of L (semicolon and apostrophe). Direct cab controls work independently of keyboard layout.

| Function | TSW default keys |
|---|---|
| Increase / decrease power | `A` / `D` |
| Apply / ease the train brake | `apostrophe` / `semicolon` for separate handles, `D` / `A` for combined handles |
| Step the reverser | `W` / `S` |
| Left / right passenger doors | `Y` / `U` where provided |
| Headlights, cab light, gauges | `H` / `SHIFT+H`, `L`, `I` where no direct mapping is available |
| Signaller | `TAB` opens the interaction menu. The Koploper uses a dedicated cab contact. |
| Emergency brake | Direct on the Koploper and on BR 143, BR 111 and 766 cabs that report a dedicated valve. Other profiles send `BACKSPACE`. Check the result in TSW. [Using the red key](QUICKSTART.md#emergency-braking-in-tsw) |

### US brakes

For a shared power and dynamic brake handle, select **Idle** and check the cab. Open **Systems** and press **Dyn. brake +** for each step. On AC4400CW and Tri-Rail cab cars the first step is **Setup**. Use **Dyn. brake −** to back off one step, or **Dyn. off** to request idle. If the handle is between mapped positions, return it to idle in the cab. The separate train brake stays available.

Where **Start-up** offers **Service**, **Suppression** and **Handle off**, the brake axis covers the ordinary service range. If the brake starts in Handle Off, select **Service** at a standstill and check the cab indication.

On the NJT ALP-46, ALP-45DP and Multi-Level cab car, the brake lever selects a valve position. The positions on the axis are release, hold (labelled **Locked**), **Lap** and **Service**. Watch the pressure as the valve stays in position.

## Netherlands

[Find a train](#find-a-train) · [Route index](#route-index)

<a name="nl-electric-multiple-units"></a>

### Electric multiple units

<a name="train-ns-icmm3-koploper"></a>

#### NS ICMm3 Koploper

**ICMm 3** · Zwolle – Groningen · sBk / mBfk · ATB

- **Direct driving controls** — power · train brake · master key · reverser · high and low horns · wipers · brake pin · signaller contact
- **Direct safety controls** — ATB enable · ATB acknowledge · ATB release · vigilance switch
- **Direct lights** — front, tail, dark and top presets · individual lamps · front dim · saloon · cab · door light · gauges and dimmer · indicators · Night
- **Shortcuts** — doors `Y`/`U`

Stop, set power to **Idle**, select **Neutral** and hold **Start-up → Cab setup** for one second. Check the brake pin before releasing from step 7. On **Lights**, the three lamp buttons let you adjust a preset one lamp at a time.

<a name="train-ns-sng3-sprinter"></a>

#### NS SNG3 Sprinter

**SNG 3** · Zwolle – Groningen · mBk / mABk · ATB

- **Direct driving controls** — combined power and brake · master key · reverser · high and low horns · wipers · parking brake · blinds · brake test
- **Direct safety controls** — ATB enable · vigilance switch
- **Direct lights** — Lights on · Lights off · Reading · Brightness · Cab · Headlights · Intensity
- **Shortcuts** — doors `Y`/`U` · acknowledge `Q`

Use **SNG extras** for the parking brake and blinds. The parking indicator combines valve position and brake force. For **Destination**, stop and enlarge the left cab display. Each command clicks a screen position, so check the selected unit and its destination in TSW.

## Germany

[Find a train](#find-a-train) · [Route index](#route-index)

<a name="de-electric-multiple-units"></a>

### Electric multiple units

<a name="train-db-br-406-ice-3m"></a>

#### DB BR 406 ICE 3M

**ICE 3M** · Köln – Aachen high-speed line, Mannheim – Kaiserslautern · End car 0 / End car 5 · PZB

- **Direct driving controls** — power · train brake · reverser · high and low horns · wipers
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Cab · Gauges + · Gauges − · Indicators + · Indicators − · Headlights
- **Shortcuts** — master key `CTRL+W` · doors `Y`/`U`

The centre direction position is **Off**. Select **Idle** and check the cab handle before changing direction. The two brightness pairs control gauges and indicators independently.

<a name="train-db-br-411-ice-t"></a>

#### DB BR 411 ICE T

**ICE T** · Dresden – Leipzig · TW 0 / TW 5 · PZB

- **Direct driving controls** — power · train brake · reverser · high and low horns · wipers
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Cab · Desk · Desk + · Desk − · Headlights
- **Shortcuts** — master key `CTRL+W` · doors `Y`/`U`

The centre direction position is **Off**. Check the traction handle when selecting **Idle**, especially if it stops at Min.

<a name="train-db-br-425"></a>

#### DB BR 425

**BR 425** · Mannheim – Kaiserslautern · Base cab / Rear cab · PZB

- **Direct driving controls** — combined power and brake · reverser with key-out · wipers
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Lights on · Lights off · Cab on · Cab off · Reading · Brightness · Gauges · Headlights
- **Shortcuts** — doors `Y`/`U` · horn `SPACE`

The selector has a separate Out position. Use **Start-up → Master key** to choose neutral from Out, then choose a direction under **Drive**. Look for the wiper park position on **Cab**.

<a name="train-db-br-442-talent-2"></a>

#### DB BR 442 Talent 2

**BR 442** · Dresden – Leipzig, Dresden – Riesa, Köln – Aachen high-speed line · T1 / T2 · PZB

- **Direct driving controls** — combined power and brake · reverser · high and low horns
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Lights on · Lights off · Cab · Brightness · Gauges
- **Shortcuts** — master key `CTRL+W` · doors `Y`/`U` · wipers +/− `V`/`SHIFT+V`

The centre position is **Neutral**. RailDeck selects the matching reverser for the route version.

<a name="de-electric-locomotives"></a>

### Electric locomotives

<a name="train-br-146-2-ttc"></a>

#### BR 146.2 TTC

**146 TTC** · Training Center · PZB

- **Direct driving controls** — power · train brake · electric brake · master key · reverser · high and low horns · wipers · parking brake
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Lights on · Lights off · Cab · Desk · Dimmer · Gauges · Headlights · High beam
- **Shortcuts** — doors `Y`/`U`

Use **Systems** for the parking brake when both contacts are available. For Dresden routes, see the [route locomotive](#train-db-br-146-2).

<a name="train-db-br-111"></a>

#### DB BR 111

**BR 111** · Mannheim – Kaiserslautern · PZB

- **Direct driving controls** — tap changer with run-up and hold · train brake · master key · brake key · reverser · horn · wipers
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl · Sifa acknowledge
- **Direct lights** — Saloon · Cab · Desk · Dimmer · Gauges · Left light · Top light · Right light
- **Shortcuts** — doors `Y`/`U`

Hold the power keys to run up or down. Release for Hold and select Idle for Off. The wiper selector has a park position.

<a name="train-db-br-143"></a>

#### DB BR 143

**BR 143** · Dresden – Leipzig, Dresden – Riesa · 2 cab classes · PZB

**Dresden – Leipzig**

- **Direct driving controls** — speed selector · train brake · master key · brake key · reverser · high and low horns · wipers
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl · Sifa acknowledge
- **Direct lights** — Lights on · Lights off · Desk · Gauges · Panel · Left light · Top light · Right light
- **Shortcuts** — doors `Y`/`U`

**Dresden – Riesa**

- **Direct driving controls** — speed selector · train brake · master key · brake key · reverser · high and low horns · buzzer · wipers
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl · Sifa acknowledge
- **Direct lights** — Lights on · Lights off · Desk · Gauges · Cab · Left light · Top light · Right light
- **Shortcuts** — doors `Y`/`U`

The speed selector has Off, On and target speeds up to 120 km/h. The two routes have different brake steps. Only the Dresden – Riesa mapping includes the signal buzzer.

<a name="train-db-br-146-2"></a>

#### DB BR 146.2

**BR 146.2** · Dresden – Leipzig, Dresden – Riesa · 2 cab classes · PZB

- **Direct driving controls** — power · train brake · electric brake · master key · reverser · high and low horns · wipers · parking brake
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Lights on · Lights off · Cab · Desk · Dimmer · Gauges · Headlights · High beam
- **Shortcuts** — doors `Y`/`U`

With the service brake applied at a standstill, look under **Systems** for the parking brake. Both cab buttons must be available. The [Training Center locomotive](#train-br-146-2-ttc) has a separate profile.

<a name="train-db-br-185-2"></a>

#### DB BR 185.2

**BR 185.2** · Dresden – Leipzig, Mannheim – Kaiserslautern · 2 cab classes · PZB

- **Direct driving controls** — power · train brake · electric brake · master key · reverser · high and low horns · wipers · parking brake
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Cab · Desk · Dimmer · Gauges · Headlights · Intensity

Wait for the active end to be identified. With the service brake applied at a standstill, use **Systems** for the parking brake. Check the indicated force before moving.

<a name="train-mrce-br-185-5"></a>

#### MRCE BR 185.5

**BR 185.5** · Dresden – Riesa · PZB

- **Direct driving controls** — power · train brake · electric brake · master key · reverser · high and low horns · wipers · parking brake
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Cab · Desk · Dimmer · Gauges · Headlights · Intensity

The MRCE version has its own profile. The parking brake controls appear under **Systems** when both contacts are available.

<a name="de-diesel-locomotives"></a>

### Diesel locomotives

<a name="train-db-br-294"></a>

#### DB BR 294

**BR 294** · DB BR 294 for Dresden – Leipzig · PZB

- **Direct driving controls** — power and brake controller on Notches · control stand unlock · locomotive or train brake selector · indirect brake cut-in · engine start · traction lock release · sander
- **Direct safety controls** — PZB switch · Sifa switch
- **Direct lights** — Cab · Gauges · Front L · Front top · Front R · Rear L · Rear top · Rear R
- **Shortcuts** — power +/− `A`/`D` · train brake +/− `apostrophe`/`semicolon` · direction +/− `W`/`S` · master key `CTRL+W` · horn `SPACE` · wipers +/− `V`/`SHIFT+V` · Wachsam `PAGEDOWN` · Release (Frei) `END` · Befehl `DELETE`

The driving strip uses step keys. On **Notches**, check the side shown on **Panel**. A seat can be occupied while both control stands are locked. With the locomotive stopped and secured, hold **Panel** to request control. A green indicator confirms the active stand. Select **Loco brake** or **Train brake** and check the cab indicator. **Release** releases the brake and reduces power. See [setting up the BR 294](QUICKSTART.md#br-294).

<a name="train-dbb-br-363"></a>

#### DBB BR 363

**BR 363** · Dresden – Leipzig, Dresden – Riesa · 2 cab classes · PZB

- **Direct driving controls** — driver's brake valve on Notches · power handle with run-up and hold · spring-centred reverser · independent brake
- **Direct safety controls** — PZB switch · Sifa switch
- **Direct lights** — Cab · Gauges · Front L · Front top · Front R · Rear L · Rear top · Rear R
- **Shortcuts** — train brake +/− `apostrophe`/`semicolon` · direction +/− `W`/`S` · master key `CTRL+W` · horn `SPACE` · wipers +/− `V`/`SHIFT+V` · Wachsam `PAGEDOWN` · Release (Frei) `END` · Befehl `DELETE`

When TSW identifies the left or right desk, **Notches** shows its direct controls. Press **Panel** once before choosing a direction. It lights up while that desk is active. Hold **Power +** to run up. Releasing it holds the power. The independent brake keeps its pressure until you hold **Loco brake −**. Without an identified desk, power and braking use step keys. The six front and rear lamps are mapped separately.

<a name="de-driving-trailers-and-cab-cars"></a>

### Driving trailers and cab cars

<a name="train-dabpbzfa-766-ttc"></a>

#### DABpbzfa 766 TTC

**766 TTC** · Training Center · PZB

- **Direct driving controls** — power · train brake · electric brake · master key · brake key · reverser · high and low horns · wipers
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Lights on · Lights off · Car on · Car dim · Car off · Cab · Gauges · Headlights
- **Shortcuts** — doors `Y`/`U`

Choose this entry for the Training Center driving trailer. The [route versions](#train-db-766-2-dbpbzfa) appear under a separate deck key.

<a name="train-db-766-2-dbpbzfa"></a>

#### DB 766.2 DBpbzfa

**DB 766** · Dresden – Leipzig, Dresden – Riesa, Mannheim – Kaiserslautern, European Content Pack · 4 cab classes · PZB

- **Direct driving controls** — power · train brake · electric brake · master key · brake key · reverser · high and low horns · wipers
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl
- **Direct lights** — Lights on · Lights off · Car on · Car dim · Car off · Cab · Gauges · Headlights
- **Shortcuts** — doors `Y`/`U`

The four content sources share one RailDeck profile. The Training Center car has its own [766 TTC profile](#train-dabpbzfa-766-ttc).

## Austria

[Find a train](#find-a-train) · [Route index](#route-index)

<a name="at-electric-multiple-units"></a>

### Electric multiple units

<a name="train-obb-4024-talent"></a>

#### ÖBB 4024 Talent

**ÖBB 4024** · Semmeringbahn · T1 / T2 · PZB

- **Direct driving controls** — combined power and brake · door side selector · master key · cab activation · reverser · high and low horns · wipers · parking brake
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei) · Befehl · Sifa acknowledge
- **Direct lights** — Saloon · Cab · Desk · Gauges · Gauge dim · Headlights · Direct light

Stop with full service braking. Insert **Master key**. Check **Enable cab** against the HUD. If the cab is inactive, operate the switch with the direction set to Off, then recheck the key. Choose **Drive → Forward**, then **Start-up → Brake handle → Drive**. Check the parking brake under **Systems**. **Left** and **Right** select a door release side. Press that side again to lock the doors. Check the actual door state in TSW. [Dovetail start-up guide](https://support.dovetailgames.com/hc/en-us/articles/28572793263250-Semmeringbahn-Gameplay-Guide)

<a name="at-electric-locomotives"></a>

### Electric locomotives

<a name="train-obb-1116-taurus"></a>

#### ÖBB 1116 Taurus

**ÖBB 1116** · Semmeringbahn · PZB

- **Direct driving controls** — power · train brake · electric brake · master key · reverser · high and low horns · wipers · parking brake
- **Direct safety controls** — PZB switch · Sifa switch · Wachsam · Release (Frei)
- **Direct lights** — Lights on · Lights off · Reading · Desk · Cab L · Cab R · Gauges + · Gauges −
- **Shortcuts** — doors `Y`/`U` · Befehl `DELETE`

At a standstill with power at idle, use **Start-up → Master key** to insert the reverser handle. Select **Neutral**, then **Forward**. Check **Systems → Dyn. brake** separately. The first power step is **Min**. Use **Start-up → Direction** to select **Off** before removing the handle. The **Override** key uses the game binding for Befehl.

## Great Britain

[Find a train](#find-a-train) · [Route index](#route-index)

<a name="gb-electric-multiple-units"></a>

### Electric multiple units

<a name="train-class-323-ttc"></a>

#### Class 323 TTC

**323 TTC** · Training Center · DMS A / DMS B · AWS

- **Direct driving controls** — combined power and brake · master key · reverser · high and low horns · buzzer · sander · wipers
- **Direct safety controls** — AWS switch · AWS reset · DSD switch · driver's reminder appliance
- **Direct lights** — Lights on · Lights off · Desk · Cab · Headlights · Tail lights
- **Shortcuts** — doors `Y`/`U`

Off and Neutral are separate positions. The buzzer is a separate door-panel contact.

<a name="gb-diesel-multiple-units"></a>

### Diesel multiple units

<a name="train-gwr-class-150-2"></a>

#### GWR Class 150/2

**GWR 150/2** · Riviera Line · DMS / DMSL · AWS

- **Direct driving controls** — power · train brake · [door status by car](QUICKSTART.md#class-1502-153-and-802-doors) · left and right door release with a shared close button · master key · reverser · high and low horns · buzzer · sander · wipers
- **Direct safety controls** — AWS reset · DSD switch · driver's reminder appliance
- **Direct lights** — Lights on · Lights off · Desk · Cab · Crew · Gauges · Markers · Headlights
- **Shortcuts** — door shortcuts on Cab `Y`/`U` · AWS switch `CTRL+ENTER`

The Riviera Line version has a headlight control in its lighting bank. For Cardiff, see the [TfW version](#train-tfw-class-150-2).

<a name="train-tfw-class-150-2"></a>

#### TfW Class 150/2

**TfW 150/2** · Cardiff City Commuter · DMS / DMSL · AWS

- **Direct driving controls** — power · train brake · [door status by car](QUICKSTART.md#class-1502-153-and-802-doors) · left and right door release with a shared close button · master key · reverser · high and low horns · buzzer · sander · wipers
- **Direct safety controls** — AWS reset · DSD switch · driver's reminder appliance
- **Direct lights** — Lights on · Lights off · Desk · Cab · Crew · Gauges · Markers · Tail lights
- **Shortcuts** — door shortcuts on Cab `Y`/`U` · AWS switch `CTRL+ENTER`

Select the TfW entry for Cardiff. Its lighting bank includes a tail light control. The [GWR version](#train-gwr-class-150-2) has a different lighting bank.

<a name="train-tfw-class-153-prm"></a>

#### TfW Class 153 PRM

**153 PRM** · Cardiff City Commuter · AWS

- **Direct driving controls** — power · train brake · [door status by car](QUICKSTART.md#class-1502-153-and-802-doors) · left and right door release with a shared close button · master key · reverser · high and low horns · sander · wipers
- **Direct safety controls** — AWS reset · driver's reminder appliance
- **Direct lights** — Lights L on · Lights L off · Cab L · Board L · Lights S on · Lights S off · Cab S · Board S
- **Shortcuts** — door shortcuts on Cab `Y`/`U` · AWS switch `CTRL+ENTER` · DSD switch `SHIFT+ENTER`

RailDeck needs to identify the large (L) or small (S) desk. Match the light buttons to the desk letter. The PRM Lite vehicle has its own profile.

<a name="train-tfw-class-153-prm-lite"></a>

#### TfW Class 153 PRM Lite

**153 Lite** · Cardiff City Commuter · AWS

- **Direct driving controls** — power · train brake · [door status by car](QUICKSTART.md#class-1502-153-and-802-doors) · left and right door release with a shared close button · master key · reverser · high and low horns · sander · wipers
- **Direct safety controls** — AWS reset · driver's reminder appliance
- **Direct lights** — Lights L on · Lights L off · Cab L · Board L · Lights S on · Lights S off · Cab S · Board S
- **Shortcuts** — door shortcuts on Cab `Y`/`U` · AWS switch `CTRL+ENTER` · DSD switch `SHIFT+ENTER`

The large and small desks use distinct controls. If the direction or acknowledgement button is missing, check that TSW has identified the active desk.

<a name="train-xc-class-220-voyager"></a>

#### XC Class 220 Voyager

**XC 220** · Class 220 Voyager for the Riviera Line · DMSL / DMF · AWS

- **Direct driving controls** — combined power and brake · master key · reverser · high and low horns · buzzer · sander · wipers
- **Direct safety controls** — AWS switch · AWS reset · DSD switch · driver's reminder appliance
- **Direct lights** — Headlights · Desk · Cab · Ditch lights · Gauges
- **Shortcuts** — doors `Y`/`U`

At a standstill with the selector off and key out, choose **Full service → Master key → Min brake**. Select **Neutral** before **Forward**. Use **Min brake** again before changing direction. The buzzer and horn are separate controls.

<a name="gb-bi-mode-multiple-units"></a>

### Bi-mode multiple units

<a name="train-gwr-class-802-5-cars"></a>

#### GWR Class 802 (5 cars)

**802 ×5** · Riviera Line · DPTF / DPTS · AWS

- **Direct driving controls** — combined power and brake · [door status by car](QUICKSTART.md#class-1502-153-and-802-doors) · left and right door release and closing · master key · reverser · high and low horns · buzzer · wheel slip/slide button · wipers
- **Direct safety controls** — AWS switch · AWS reset · DSD switch · driver's reminder appliance
- **Direct lights** — Read L · Read R · Desk · Cab · Centre · Spotlight · Headlights
- **Shortcuts** — door shortcuts on Cab `Y`/`U`

Choose the five-car unit by its **×5** label. Direction Off and Neutral are separate positions.

<a name="train-gwr-class-802-9-cars"></a>

#### GWR Class 802 (9 cars)

**802 ×9** · Riviera Line · DPTF / DPTS · AWS

- **Direct driving controls** — combined power and brake · [door status by car](QUICKSTART.md#class-1502-153-and-802-doors) · left and right door release and closing · master key · reverser · high and low horns · buzzer · wheel slip/slide button · wipers
- **Direct safety controls** — AWS switch · AWS reset · DSD switch · driver's reminder appliance
- **Direct lights** — Read L · Read R · Desk · Cab · Centre · Spotlight · Headlights
- **Shortcuts** — door shortcuts on Cab `Y`/`U`

The nine-car profile uses **×9**. The left and right reading lights have separate controls.

<a name="gb-underground-trains"></a>

### Underground trains

<a name="train-lu-1972-mk-ii-tube-stock"></a>

#### LU 1972 Mk II Tube Stock

**LU 1972** · Bakerloo Line · Mk II 32 / Mk II 35 · Tripcock

- **Direct driving controls** — combined power and brake · control key and switch · direction key and selector · deadman button · two-way whistle · wipers
- **Direct lights** — Light + air · Lights off · Cab
- **Shortcuts** — doors `Y`/`U` · acknowledge `Q`

On **Start-up**, select **Control key**, **Control** and **Reverser key** in order. Choose **Inter** and press **Vigilance**. The special brake positions are Shutdown, Emer. notch, Service, Lap and EP max. The physical axis takes over in the normal braking range.

<a name="gb-diesel-locomotives"></a>

### Diesel locomotives

<a name="train-class-66-ttc"></a>

#### Class 66 TTC

**66 TTC** · Training Center · AWS

- **Direct driving controls** — power · spring-centred train brake · master key · reverser · high and low horns · parking brake
- **Direct safety controls** — AWS reset
- **Direct lights** — Desk · Cab · Gauges · Tail lights · Dimmer
- **Shortcuts** — wipers +/− `V`/`SHIFT+V` · AWS switch `CTRL+ENTER` · DSD switch `SHIFT+ENTER`

Once the active end is known, hold the brake keys to apply or release. Let go to hold the current pressure. Watch the cab gauges. The physical brake axis uses relative steps. The parking brake indicator follows its application in the simulator. An ellipsis means it is moving.

<a name="gb-steam-locomotives"></a>

### Steam locomotives

<a name="train-stanier-8f-ttc"></a>

#### Stanier 8F TTC

**8F TTC** · Training Center

- **Direct driving controls** — regulator · vacuum brake · front and rear sanding · cylinder cocks · firebox door · blower · small and large ejectors · front and rear dampers · live and exhaust steam injectors with separate water valves · reverser · whistle
- **Direct lights** — Lamp 1 · Lamp 2 · Lamp 3 · Lamp 4

Stop with the regulator closed and both brakes fully applied. On Drive, select Neutral before changing direction. Forward and Reverse request 75%. The two Direction keys adjust the wheel in 5-point steps. Hold the front or rear sand key under Safety. Start-up has the ejectors and dampers. Systems has both injectors. The automatic fireman can move a control back.

## United States

[Find a train](#find-a-train) · [Route index](#route-index)

<a name="us-electric-multiple-units"></a>

### Electric multiple units

<a name="train-njt-arrow-iii"></a>

#### NJT Arrow III

**Arrow III** · Morristown · B car / Cab car · ACSES · [Service brake positions](#us-brakes)

- **Direct driving controls** — shared direction and power handle · train brake · control plug · horn · exterior bell · sander · brake cut-in · engine run · generator field · traction control cut-in
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Lights 1 · Lights 2 · Lights 3 · Vestibule · Steps · Headlights · Markers · Ditch lights
- **Shortcuts** — doors `Y`/`U` · wipers +/− `V`/`SHIFT+V`

In neutral, insert the control plug with **Start-up → Master key**. Select direction at a standstill. The first position selects direction. Further movement adds power. Return to idle and then neutral to reverse.

<a name="us-electric-locomotives"></a>

### Electric locomotives

<a name="train-njt-alp-46"></a>

#### NJT ALP-46

**ALP-46** · Morristown · ACSES · [Brake valve](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · [dynamic brake on the power handle](#us-brakes) · master key · reverser · horn · exterior bell · brake cut-in button and valve feedback · wipers
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Desk R · Desk L · Boarding · Gauges · Headlight · Rear light · Markers
- **Shortcuts** — doors `Y`/`U`

Return the shared power handle from dynamic braking to the power range before taking traction. The [NJT brake valve](#us-brakes) uses timed pressure changes.

<a name="us-dual-mode-locomotives"></a>

### Dual-mode locomotives

<a name="train-njt-alp-45dp"></a>

#### NJT ALP-45DP

**ALP-45DP** · NJT ALP-45DP for Morristown · ACSES · [Brake valve](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · [dynamic brake on the power handle](#us-brakes) · master key · reverser · horn · exterior bell · brake cut-in button and valve feedback · wipers
- **Direct lights** — Desk R · Desk L · Boarding · Gauges · Headlight · Rear light · Markers · Rear marker
- **Shortcuts** — doors `Y`/`U` · acknowledge `Q`

Check the power handle before applying traction. The train brake is a [timed valve](#us-brakes) and the independent brake has a separate control.

<a name="us-diesel-locomotives"></a>

### Diesel locomotives

<a name="train-csx-ac4400cw-yn2"></a>

#### CSX AC4400CW YN2

**AC4400** · YN2 · Sand Patch Grade · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · [dynamic brake on the power handle](#us-brakes) · reverser · horn · exterior bell · sander · engine run · generator field · control switch · brake cut-in to Lead · MU-2A to Lead
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Desk R · Desk L · Dimmer R · Cab · Gauges · Headlight · Rear light
- **Shortcuts** — master key `CTRL+W` · wipers +/− `V`/`SHIFT+V`

With the reverser in Neutral, the cab blocks **Setup**. Select a direction at a standstill. In **Systems**, the first step from idle selects **Setup**. The next steps select B1 to B8. Use **Dyn. off** and check for idle before applying power.

<a name="train-csx-ac4400cw-yn3b"></a>

#### CSX AC4400CW YN3b

**AC4400** · YN3b · Sand Patch Grade · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · [dynamic brake on the power handle](#us-brakes) · reverser · horn · exterior bell · sander · engine run · generator field · control switch · brake cut-in to Lead · MU-2A to Lead
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Desk R · Desk L · Dimmer R · Cab · Gauges · Headlight · Rear light
- **Shortcuts** — master key `CTRL+W` · wipers +/− `V`/`SHIFT+V`

With the reverser in Neutral, the cab blocks **Setup**. Select a direction at a standstill. In **Systems**, the first step from idle selects **Setup**. The next steps select B1 to B8. Use **Dyn. off** and check for idle before applying power.

<a name="train-csx-gp38-2-yn2"></a>

#### CSX GP38-2 YN2

**GP38-2** · YN2 · Sand Patch Grade · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · master key · reverser · horn · exterior bell · sander · engine run · generator field · control and fuel pump · brake cut-in to Freight · MU-2A to Lead
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Cab R · Cab L · Gauges · Steps · Number · Headlight · Rear light · Ditch lights
- **Shortcuts** — wipers +/− `V`/`SHIFT+V`

Both liveries have separate train and independent brakes. Stop with power at idle. Check **Start-up → Master key** and insert the handle before choosing a direction. Neutral is the centre notch. The direction keys show **Locked** if the cab has not enabled the lever.

<a name="train-csx-gp38-2-yn3b"></a>

#### CSX GP38-2 YN3b

**GP38-2** · YN3b · Sand Patch Grade · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · master key · reverser · horn · exterior bell · sander · engine run · generator field · control and fuel pump · brake cut-in to Freight · MU-2A to Lead
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Cab R · Cab L · Gauges · Steps · Number · Headlight · Rear light · Ditch lights
- **Shortcuts** — wipers +/− `V`/`SHIFT+V`

Both liveries have separate train and independent brakes. Stop with power at idle. Check **Start-up → Master key** and insert the handle before choosing a direction. Neutral is the centre notch. The direction keys show **Locked** if the cab has not enabled the lever.

<a name="train-csx-sd40-2-yn2"></a>

#### CSX SD40-2 YN2

**SD40-2** · YN2 · Sand Patch Grade · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · master key · reverser · horn · exterior bell · sander · engine run · generator field · control and fuel pump · brake cut-in to Freight · MU-2A to Lead
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Cab R · Cab L · Gauges · Steps · Number · Headlight · Rear light · Ditch lights
- **Shortcuts** — wipers +/− `V`/`SHIFT+V`

Insert the reverser handle before applying power. The [Training Center version](#train-sd40-2-ttc) has a separate profile.

<a name="train-csx-sd40-2-yn3b"></a>

#### CSX SD40-2 YN3b

**SD40-2** · YN3b · Sand Patch Grade · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · master key · reverser · horn · exterior bell · sander · engine run · generator field · control and fuel pump · brake cut-in to Freight · MU-2A to Lead
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Cab R · Cab L · Gauges · Steps · Number · Headlight · Rear light · Ditch lights
- **Shortcuts** — wipers +/− `V`/`SHIFT+V`

Insert the reverser handle before applying power. The [Training Center version](#train-sd40-2-ttc) has a separate profile.

<a name="train-mbta-f40ph-3c"></a>

#### MBTA F40PH-3C

**F40PH** · Boston – Worcester · ACSES · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · master key · reverser · horn · crossing horn sequence · exterior bell · sander · brake cut-in · engine run · generator field · control and fuel pump · parking brake
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Cab R · Cab L · Gauges · Steps · Headlight · Rear light · Front marker · Rear marker
- **Shortcuts** — doors `Y`/`U` · wipers +/− `V`/`SHIFT+V`

Drive includes the manual horn and bell. Cab has the horn sequence. The wipers use game bindings.

<a name="train-mbta-hsp46"></a>

#### MBTA HSP46

**HSP46** · Boston Providence Gameplay Pack, Boston – Worcester · 2 cab classes · ACSES · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · master key · reverser · horn · crossing horn sequence · brake cut-in · engine run · generator field · control switch · wipers · parking brake
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Read R · Read L · Cab · Gauges · Headlight · Rear light · Front marker · Rear marker
- **Shortcuts** — doors `Y`/`U`

Drive has separate buttons for the manual horn and the crossing sequence. The independent brake is separate from the train brake.

<a name="train-sd40-2-ttc"></a>

#### SD40-2 TTC

**SD40 TTC** · Training Center · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · independent brake · master key · reverser · horn · exterior bell · sander · engine run · generator field · control and fuel pump · brake cut-in to Freight · MU-2A to Lead
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Cab R · Cab L · Gauges · Steps · Number · Headlight · Rear light
- **Shortcuts** — wipers +/− `V`/`SHIFT+V`

Insert the reverser handle first. The Training Center profile uses its own throttle and brake steps.

<a name="us-driving-trailers-and-cab-cars"></a>

### Driving trailers and cab cars

<a name="train-mbta-ctc-3"></a>

#### MBTA CTC-3

**CTC-3** · Boston Providence Gameplay Pack, Boston – Worcester · 2 cab classes · ACSES · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · reverser with key-out · horn · exterior bell · sander · brake cut-in · engine run · generator field
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Cab · Steps · Headlights · Markers
- **Shortcuts** — doors `Y`/`U` · wipers +/− `V`/`SHIFT+V`

Key-out is a position on the reverser. Select full service if the brake starts in Handle Off.

<a name="train-mbta-rotem-ctc-5"></a>

#### MBTA Rotem CTC-5

**CTC-5** · Boston Providence Gameplay Pack, Boston – Worcester · 2 cab classes · ACSES · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · reverser with key-out · horn · exterior bell · sander · brake cut-in button and valve feedback · wipers
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Vestibule · Steps · Number · Cab · Gauges · Headlights
- **Shortcuts** — doors `Y`/`U`

The reverser includes key-out. Check the selected direction and brake detent after leaving Handle Off.

<a name="train-njt-multi-level-cab-car"></a>

#### NJT Multi-Level Cab Car

**NJT ML** · US Content Pack · ACSES · [Brake valve](#us-brakes)

- **Direct driving controls** — power · train brake · [dynamic brake on the power handle](#us-brakes) · master key · reverser · horn · exterior bell · brake cut-in button and valve feedback · engine run · generator field · wipers
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Reading · Brightness · Map light · Cab · Gauges · Vestibule · Headlights · Markers
- **Shortcuts** — doors `Y`/`U`

This cab car belongs to the US Content Pack entry in the catalogue. It uses the [NJT brake valve](#us-brakes).

<a name="train-tri-rail-rotem-bi-level-cab-car"></a>

#### Tri-Rail Rotem Bi-Level Cab Car

**Rotem** · US Content Pack · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · [dynamic brake on the power handle](#us-brakes) · master key · reverser · horn · exterior bell · sander · cab setup switch · brake cut-in · engine run · generator field · fuel pump
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Reading · Cab · Gauges · Number · Headlights · Markers
- **Shortcuts** — doors `Y`/`U` · wipers +/− `V`/`SHIFT+V`

Stop in neutral with full service applied and select **Start-up → Cab setup** before the control switches. Return the power handle to its traction range before using the power axis.

<a name="train-tri-rail-rotem-bi-level-palm-cloud"></a>

#### Tri-Rail Rotem Bi-Level Palm Cloud

**Palm Cloud** · US Content Pack · Alerter · [Service brake positions](#us-brakes)

- **Direct driving controls** — power · train brake · [dynamic brake on the power handle](#us-brakes) · master key · reverser · horn · exterior bell · sander · cab setup switch · brake cut-in · engine run · generator field · fuel pump
- **Direct safety controls** — alerter acknowledge
- **Direct lights** — Reading · Cab · Gauges · Number · Headlights · Markers
- **Shortcuts** — doors `Y`/`U` · wipers +/− `V`/`SHIFT+V`

Use **Start-up → Cab setup** at a standstill in neutral with full service applied. Insert the handle before choosing a direction. The power axis is available only in the traction range.

## Route index

These are the route and pack labels in RailDeck’s catalogue. A listing identifies the mapped version. The services available to you depend on the content you own and the selected timetable.

| Route or content pack | Train profiles |
|---|---|
| Bakerloo Line | [LU 1972 Mk II Tube Stock](#train-lu-1972-mk-ii-tube-stock) |
| Boston Providence Gameplay Pack | [MBTA CTC-3](#train-mbta-ctc-3) · [MBTA HSP46](#train-mbta-hsp46) · [MBTA Rotem CTC-5](#train-mbta-rotem-ctc-5) |
| Boston – Worcester | [MBTA CTC-3](#train-mbta-ctc-3) · [MBTA F40PH-3C](#train-mbta-f40ph-3c) · [MBTA HSP46](#train-mbta-hsp46) · [MBTA Rotem CTC-5](#train-mbta-rotem-ctc-5) |
| Cardiff City Commuter | [TfW Class 150/2](#train-tfw-class-150-2) · [TfW Class 153 PRM](#train-tfw-class-153-prm) · [TfW Class 153 PRM Lite](#train-tfw-class-153-prm-lite) |
| Class 220 Voyager for the Riviera Line | [XC Class 220 Voyager](#train-xc-class-220-voyager) |
| DB BR 294 for Dresden – Leipzig | [DB BR 294](#train-db-br-294) |
| Dresden – Leipzig | [DB 766.2 DBpbzfa](#train-db-766-2-dbpbzfa) · [DB BR 143](#train-db-br-143) · [DB BR 146.2](#train-db-br-146-2) · [DB BR 185.2](#train-db-br-185-2) · [DB BR 411 ICE T](#train-db-br-411-ice-t) · [DB BR 442 Talent 2](#train-db-br-442-talent-2) · [DBB BR 363](#train-dbb-br-363) |
| Dresden – Riesa | [DB 766.2 DBpbzfa](#train-db-766-2-dbpbzfa) · [DB BR 143](#train-db-br-143) · [DB BR 146.2](#train-db-br-146-2) · [DB BR 442 Talent 2](#train-db-br-442-talent-2) · [DBB BR 363](#train-dbb-br-363) · [MRCE BR 185.5](#train-mrce-br-185-5) |
| European Content Pack | [DB 766.2 DBpbzfa](#train-db-766-2-dbpbzfa) |
| Köln – Aachen high-speed line | [DB BR 406 ICE 3M](#train-db-br-406-ice-3m) · [DB BR 442 Talent 2](#train-db-br-442-talent-2) |
| Mannheim – Kaiserslautern | [DB 766.2 DBpbzfa](#train-db-766-2-dbpbzfa) · [DB BR 111](#train-db-br-111) · [DB BR 185.2](#train-db-br-185-2) · [DB BR 406 ICE 3M](#train-db-br-406-ice-3m) · [DB BR 425](#train-db-br-425) |
| Morristown | [NJT ALP-46](#train-njt-alp-46) · [NJT Arrow III](#train-njt-arrow-iii) |
| NJT ALP-45DP for Morristown | [NJT ALP-45DP](#train-njt-alp-45dp) |
| Riviera Line | [GWR Class 150/2](#train-gwr-class-150-2) · [GWR Class 802 (5 cars)](#train-gwr-class-802-5-cars) · [GWR Class 802 (9 cars)](#train-gwr-class-802-9-cars) |
| Sand Patch Grade | [CSX AC4400CW YN2](#train-csx-ac4400cw-yn2) · [CSX AC4400CW YN3b](#train-csx-ac4400cw-yn3b) · [CSX GP38-2 YN2](#train-csx-gp38-2-yn2) · [CSX GP38-2 YN3b](#train-csx-gp38-2-yn3b) · [CSX SD40-2 YN2](#train-csx-sd40-2-yn2) · [CSX SD40-2 YN3b](#train-csx-sd40-2-yn3b) |
| Semmeringbahn | [ÖBB 1116 Taurus](#train-obb-1116-taurus) · [ÖBB 4024 Talent](#train-obb-4024-talent) |
| Training Center | [BR 146.2 TTC](#train-br-146-2-ttc) · [Class 323 TTC](#train-class-323-ttc) · [Class 66 TTC](#train-class-66-ttc) · [DABpbzfa 766 TTC](#train-dabpbzfa-766-ttc) · [SD40-2 TTC](#train-sd40-2-ttc) · [Stanier 8F TTC](#train-stanier-8f-ttc) |
| US Content Pack | [NJT Multi-Level Cab Car](#train-njt-multi-level-cab-car) · [Tri-Rail Rotem Bi-Level Cab Car](#train-tri-rail-rotem-bi-level-cab-car) · [Tri-Rail Rotem Bi-Level Palm Cloud](#train-tri-rail-rotem-bi-level-palm-cloud) |
| Zwolle – Groningen | [NS ICMm3 Koploper](#train-ns-icmm3-koploper) · [NS SNG3 Sprinter](#train-ns-sng3-sprinter) |

[Back to the train finder](#find-a-train) · [Control guide](#control-guide)
