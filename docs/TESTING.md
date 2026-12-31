# Live test coverage

[Home](../README.md) · [Train guide](TRAINS.md) · [Report a control problem](https://github.com/smokkelaar/RailDeck/issues/new?template=control_bug.yml)

Last reviewed on **31 December 2026**. The test log includes 46 profiles in Train Sim World 7. A start, coast, brake and stop sequence has been recorded for **18 profiles**.

**745 of 936 direct control mappings confirmed.** Expand the list below a country’s table to see which controls need another check.

[Netherlands](#netherlands) · [Germany](#germany) · [Austria](#austria) · [Great Britain](#great-britain) · [United States](#united-states)

## Reading the table

- **Controls checked** counts distinct direct cab functions on the tested variants. A function counts after at least one confirmed change with matching feedback. Tests that restore a starting position must confirm that return as well. Controls from an interrupted test need a separate successful check. The same switch can appear on several pages. A match for one position or cab leaves other positions and variants to be checked.
- **Recorded** means one run contains traction from standstill, speed above 0.3 km/h, return to idle, braking while moving and a confirmed stop. These can be very short, low-speed tests.
- **Partial** means movement was measured and at least one stage still needs confirmation. **Pending** means the log lacks a qualifying movement sample.
- **Speed seen** gives the highest speed sampled during the indicated type of test. A recorded test takes precedence over a partial one. The number is in km/h and does not indicate the top speed of a train.
- **Still to check** groups control names with missing or inconclusive results. One name can cover several physical switches in different cabs. A listed control may have worked in one cab or position while a different one still needs testing.
- For a shunter the count includes side-specific levers only after the test log identifies the occupied desk. A confirmed function on the right leaves the left side to be tested.
- The figures exclude general keyboard shortcuts, individual display clicks and offline tests. They describe the mapped functions in the tested cabs. They do not measure USB latency, route completion or high-speed performance.

The TSC-X input tests use simulated joystick reports. Physical controller calibration is still open. To help verify a result, please include the exact route, service, driving cab, control and RailDeck version in a report.

## Results by country

### Netherlands

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [NS ICMm3 Koploper](TRAINS.md#train-ns-icmm3-koploper) | 43 / 49 | Recorded | 10.6 |
| [NS SNG3 Sprinter](TRAINS.md#train-ns-sng3-sprinter) | 23 / 24 | Recorded | 15.6 |

<details>
<summary>Still to check · Netherlands</summary>

- **NS ICMm3 Koploper** — compressor, door buzzer, headlight dimmer, pantograph compressor, traction reduction, train heating
- **NS SNG3 Sprinter** — combined power and brake handle

</details>

### Germany

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [BR 146.2 TTC](TRAINS.md#train-br-146-2-ttc) | 19 / 23 | Pending | — |
| [DABpbzfa 766 TTC](TRAINS.md#train-dabpbzfa-766-ttc) | 3 / 23 | Pending | — |
| [DB 766.2 DBpbzfa](TRAINS.md#train-db-766-2-dbpbzfa) | 21 / 23 | Recorded | 4.2 |
| [DB BR 111](TRAINS.md#train-db-br-111) | 22 / 23 | Pending | — |
| [DB BR 143](TRAINS.md#train-db-br-143) | 21 / 24 | Recorded | 4.8 |
| [DB BR 146.2](TRAINS.md#train-db-br-146-2) | 22 / 23 | Recorded | 4.2 |
| [DB BR 185.2](TRAINS.md#train-db-br-185-2) | 21 / 21 | Recorded | 4.0 |
| [DB BR 294](TRAINS.md#train-db-br-294) | 14 / 17 | Pending | — |
| [DB BR 406 ICE 3M](TRAINS.md#train-db-br-406-ice-3m) | 17 / 17 | Partial | 0.8 |
| [DB BR 411 ICE T](TRAINS.md#train-db-br-411-ice-t) | 16 / 16 | Recorded | 1.2 |
| [DB BR 425](TRAINS.md#train-db-br-425) | 15 / 16 | Recorded | 5.9 |
| [DB BR 442 Talent 2](TRAINS.md#train-db-br-442-talent-2) | 14 / 14 | Recorded | 14.6 |
| [DBB BR 363](TRAINS.md#train-dbb-br-363) | 10 / 10 | Pending | — |
| [MRCE BR 185.5](TRAINS.md#train-mrce-br-185-5) | 21 / 21 | Recorded | 3.4 |

<details>
<summary>Still to check · Germany</summary>

- **BR 146.2 TTC** — apply parking brake, electric brake, power handle, release parking brake
- **DABpbzfa 766 TTC** — brake cut-in, cab lighting, car lighting dim, car lighting off, car lighting on, electric brake, emergency valve, high horn, instrument lighting, low horn, power handle, PZB acknowledgement, PZB override, PZB release, PZB switch, reverser, Sifa switch, signal lights, train lighting off, train lighting on
- **DB 766.2 DBpbzfa** — emergency valve, power handle
- **DB BR 111** — train brake
- **DB BR 143** — master key, right wiper, wipers
- **DB BR 146.2** — power handle
- **DB BR 294** — power and brake controller, sander, traction lock reset
- **DB BR 425** — Sifa switch

</details>

### Austria

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [ÖBB 1116 Taurus](TRAINS.md#train-obb-1116-taurus) | 18 / 22 | Recorded | 1.2 |
| [ÖBB 4024 Talent](TRAINS.md#train-obb-4024-talent) | 24 / 25 | Recorded | 5.5 |

<details>
<summary>Still to check · Austria</summary>

- **ÖBB 1116 Taurus** — apply parking brake, master key, release parking brake, reverser
- **ÖBB 4024 Talent** — apply parking brake

</details>

### Great Britain

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [Class 323 TTC](TRAINS.md#train-class-323-ttc) | 14 / 18 | Pending | — |
| [Class 66 TTC](TRAINS.md#train-class-66-ttc) | 8 / 14 | Pending | — |
| [GWR Class 150/2](TRAINS.md#train-gwr-class-150-2) | 21 / 23 | Recorded | 2.4 |
| [GWR Class 802 (5 cars)](TRAINS.md#train-gwr-class-802-5-cars) | 18 / 23 | Partial | 0.5 |
| [GWR Class 802 (9 cars)](TRAINS.md#train-gwr-class-802-9-cars) | 19 / 23 | Partial | 3.4 |
| [LU 1972 Mk II Tube Stock](TRAINS.md#train-lu-1972-mk-ii-tube-stock) | 12 / 12 | Recorded | 2.9 |
| [Stanier 8F TTC](TRAINS.md#train-stanier-8f-ttc) | 6 / 18 | Pending | — |
| [TfW Class 150/2](TRAINS.md#train-tfw-class-150-2) | 21 / 23 | Recorded | 2.3 |
| [TfW Class 153 PRM](TRAINS.md#train-tfw-class-153-prm) | 22 / 33 | Partial | 1.2 |
| [TfW Class 153 PRM Lite](TRAINS.md#train-tfw-class-153-prm-lite) | 22 / 33 | Pending | — |
| [XC Class 220 Voyager](TRAINS.md#train-xc-class-220-voyager) | 15 / 17 | Recorded | 19.9 |

<details>
<summary>Still to check · Great Britain</summary>

- **Class 323 TTC** — DRA, DSD switch, master key, sander
- **Class 66 TTC** — apply parking brake, master key, power handle, release parking brake, reverser, train brake rocker
- **GWR Class 150/2** — right door release, sander
- **GWR Class 802 (5 cars)** — close left doors, close right doors, combined power and brake handle, right door release, sander
- **GWR Class 802 (9 cars)** — close left doors, close right doors, left door release, right door release
- **Stanier 8F TTC** — blower, cylinder cocks, exhaust steam injector, exhaust steam injector water valve, firebox door, front damper, large ejector, live steam injector, live steam injector water valve, power handle, rear damper, small ejector
- **TfW Class 150/2** — right door release, sander
- **TfW Class 153 PRM** — AWS acknowledgement, door closing, high horn, left door release, low horn, right door release, sander, train brake
- **TfW Class 153 PRM Lite** — AWS acknowledgement, high horn, left door release, low horn, power handle, right door release, sander, train brake, wipers
- **XC Class 220 Voyager** — DRA, sander

</details>

### United States

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [CSX AC4400CW YN2](TRAINS.md#train-csx-ac4400cw-yn2) | 12 / 18 | Pending | — |
| [CSX AC4400CW YN3b](TRAINS.md#train-csx-ac4400cw-yn3b) | 12 / 18 | Pending | — |
| [CSX GP38-2 YN2](TRAINS.md#train-csx-gp38-2-yn2) | 12 / 19 | Pending | — |
| [CSX GP38-2 YN3b](TRAINS.md#train-csx-gp38-2-yn3b) | 12 / 19 | Pending | — |
| [CSX SD40-2 YN2](TRAINS.md#train-csx-sd40-2-yn2) | 13 / 19 | Pending | — |
| [CSX SD40-2 YN3b](TRAINS.md#train-csx-sd40-2-yn3b) | 14 / 19 | Pending | — |
| [MBTA CTC-3](TRAINS.md#train-mbta-ctc-3) | 12 / 14 | Partial | 4.9 |
| [MBTA F40PH-3C](TRAINS.md#train-mbta-f40ph-3c) | 21 / 24 | Recorded | 3.2 |
| [MBTA HSP46](TRAINS.md#train-mbta-hsp46) | 19 / 23 | Pending | — |
| [MBTA Rotem CTC-5](TRAINS.md#train-mbta-rotem-ctc-5) | 12 / 15 | Partial | 5.0 |
| [NJT ALP-45DP](TRAINS.md#train-njt-alp-45dp) | 14 / 17 | Pending | — |
| [NJT ALP-46](TRAINS.md#train-njt-alp-46) | 14 / 17 | Partial | 0.5 |
| [NJT Arrow III](TRAINS.md#train-njt-arrow-iii) | 15 / 19 | Recorded | 1.1 |
| [NJT Multi-Level Cab Car](TRAINS.md#train-njt-multi-level-cab-car) | 12 / 20 | Pending | — |
| [SD40-2 TTC](TRAINS.md#train-sd40-2-ttc) | 11 / 21 | Pending | — |
| [Tri-Rail Rotem Bi-Level Cab Car](TRAINS.md#train-tri-rail-rotem-bi-level-cab-car) | 9 / 13 | Pending | — |
| [Tri-Rail Rotem Bi-Level Palm Cloud](TRAINS.md#train-tri-rail-rotem-bi-level-palm-cloud) | 9 / 13 | Pending | — |

<details>
<summary>Still to check · United States</summary>

- **CSX AC4400CW YN2** — dynamic braking on the power handle, exterior bell, freight brake cut-in, MU-2A lead selector, reverser, sander
- **CSX AC4400CW YN3b** — dynamic braking on the power handle, exterior bell, freight brake cut-in, MU-2A lead selector, reverser, sander
- **CSX GP38-2 YN2** — exterior bell, freight brake cut-in, master key, MU-2A lead selector, power handle, reverser, sander
- **CSX GP38-2 YN3b** — exterior bell, freight brake cut-in, master key, MU-2A lead selector, power handle, reverser, sander
- **CSX SD40-2 YN2** — exterior bell, freight brake cut-in, MU-2A lead selector, power handle, reverser, sander
- **CSX SD40-2 YN3b** — exterior bell, freight brake cut-in, MU-2A lead selector, reverser, sander
- **MBTA CTC-3** — engine run, exterior bell
- **MBTA F40PH-3C** — control switch, engine run, exterior bell
- **MBTA HSP46** — brake cut-in, control switch, engine run, reverser
- **MBTA Rotem CTC-5** — exterior bell, power handle, reverser
- **NJT ALP-45DP** — dynamic braking on the power handle, exterior bell, reverser
- **NJT ALP-46** — master key, power handle, reverser
- **NJT Arrow III** — engine run, exterior bell, shared direction and power handle, traction control cut-in
- **NJT Multi-Level Cab Car** — brake cut-in button, dynamic braking on the power handle, engine run, exterior bell, generator field, master key, power handle, reverser
- **SD40-2 TTC** — control switch, engine run, exterior bell, freight brake cut-in, generator field, independent brake, MU-2A lead selector, power handle, reverser, sander
- **Tri-Rail Rotem Bi-Level Cab Car** — dynamic braking on the power handle, exterior bell, power handle, sander
- **Tri-Rail Rotem Bi-Level Palm Cloud** — dynamic braking on the power handle, exterior bell, power handle, sander

</details>
