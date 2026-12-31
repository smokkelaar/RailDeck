# Live test coverage

[Home](../README.md) · [Train guide](TRAINS.md) · [Report a control problem](https://github.com/smokkelaar/RailDeck/issues/new?template=control_bug.yml)

Last reviewed on **01 January 2027**. The test log includes 46 profiles in Train Sim World 7. A start, coast, brake and stop sequence has been recorded for **46 profiles**.

**977 of 977 direct control mappings confirmed.** Expand the list below a country’s table to see which controls need another check.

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
| [NS ICMm3 Koploper](TRAINS.md#train-ns-icmm3-koploper) | 49 / 49 | Recorded | 10.6 |
| [NS SNG3 Sprinter](TRAINS.md#train-ns-sng3-sprinter) | 24 / 24 | Recorded | 15.6 |

### Germany

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [BR 146.2 TTC](TRAINS.md#train-br-146-2-ttc) | 23 / 23 | Recorded | 2.4 |
| [DABpbzfa 766 TTC](TRAINS.md#train-dabpbzfa-766-ttc) | 23 / 23 | Recorded | 2.2 |
| [DB 766.2 DBpbzfa](TRAINS.md#train-db-766-2-dbpbzfa) | 23 / 23 | Recorded | 4.2 |
| [DB BR 111](TRAINS.md#train-db-br-111) | 23 / 23 | Recorded | 3.4 |
| [DB BR 143](TRAINS.md#train-db-br-143) | 24 / 24 | Recorded | 4.8 |
| [DB BR 146.2](TRAINS.md#train-db-br-146-2) | 23 / 23 | Recorded | 4.2 |
| [DB BR 185.2](TRAINS.md#train-db-br-185-2) | 21 / 21 | Recorded | 4.0 |
| [DB BR 294](TRAINS.md#train-db-br-294) | 17 / 17 | Recorded | 3.1 |
| [DB BR 406 ICE 3M](TRAINS.md#train-db-br-406-ice-3m) | 17 / 17 | Recorded | 2.1 |
| [DB BR 411 ICE T](TRAINS.md#train-db-br-411-ice-t) | 16 / 16 | Recorded | 1.2 |
| [DB BR 425](TRAINS.md#train-db-br-425) | 16 / 16 | Recorded | 5.9 |
| [DB BR 442 Talent 2](TRAINS.md#train-db-br-442-talent-2) | 14 / 14 | Recorded | 14.6 |
| [DBB BR 363](TRAINS.md#train-dbb-br-363) | 14 / 14 | Recorded | 7.9 |
| [MRCE BR 185.5](TRAINS.md#train-mrce-br-185-5) | 21 / 21 | Recorded | 3.4 |

### Austria

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [ÖBB 1116 Taurus](TRAINS.md#train-obb-1116-taurus) | 22 / 22 | Recorded | 1.2 |
| [ÖBB 4024 Talent](TRAINS.md#train-obb-4024-talent) | 25 / 25 | Recorded | 5.5 |

### Great Britain

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [Class 323 TTC](TRAINS.md#train-class-323-ttc) | 18 / 18 | Recorded | 2.7 |
| [Class 66 TTC](TRAINS.md#train-class-66-ttc) | 14 / 14 | Recorded | 2.3 |
| [GWR Class 150/2](TRAINS.md#train-gwr-class-150-2) | 23 / 23 | Recorded | 2.4 |
| [GWR Class 802 (5 cars)](TRAINS.md#train-gwr-class-802-5-cars) | 23 / 23 | Recorded | 3.7 |
| [GWR Class 802 (9 cars)](TRAINS.md#train-gwr-class-802-9-cars) | 23 / 23 | Recorded | 3.6 |
| [LU 1972 Mk II Tube Stock](TRAINS.md#train-lu-1972-mk-ii-tube-stock) | 12 / 12 | Recorded | 2.9 |
| [Stanier 8F TTC](TRAINS.md#train-stanier-8f-ttc) | 20 / 20 | Recorded | 2.2 |
| [TfW Class 150/2](TRAINS.md#train-tfw-class-150-2) | 23 / 23 | Recorded | 2.3 |
| [TfW Class 153 PRM](TRAINS.md#train-tfw-class-153-prm) | 33 / 33 | Recorded | 3.1 |
| [TfW Class 153 PRM Lite](TRAINS.md#train-tfw-class-153-prm-lite) | 33 / 33 | Recorded | 3.2 |
| [XC Class 220 Voyager](TRAINS.md#train-xc-class-220-voyager) | 17 / 17 | Recorded | 19.9 |

### United States

| Train | Controls checked | Driving sequence | Speed seen (km/h) |
| --- | ---: | --- | ---: |
| [CSX AC4400CW YN2](TRAINS.md#train-csx-ac4400cw-yn2) | 21 / 21 | Recorded | 0.5 |
| [CSX AC4400CW YN3b](TRAINS.md#train-csx-ac4400cw-yn3b) | 21 / 21 | Recorded | 1.8 |
| [CSX GP38-2 YN2](TRAINS.md#train-csx-gp38-2-yn2) | 22 / 22 | Recorded | 2.9 |
| [CSX GP38-2 YN3b](TRAINS.md#train-csx-gp38-2-yn3b) | 22 / 22 | Recorded | 2.7 |
| [CSX SD40-2 YN2](TRAINS.md#train-csx-sd40-2-yn2) | 22 / 22 | Recorded | 2.7 |
| [CSX SD40-2 YN3b](TRAINS.md#train-csx-sd40-2-yn3b) | 22 / 22 | Recorded | 2.6 |
| [MBTA CTC-3](TRAINS.md#train-mbta-ctc-3) | 14 / 14 | Recorded | 3.0 |
| [MBTA F40PH-3C](TRAINS.md#train-mbta-f40ph-3c) | 24 / 24 | Recorded | 3.2 |
| [MBTA HSP46](TRAINS.md#train-mbta-hsp46) | 23 / 23 | Recorded | 2.7 |
| [MBTA Rotem CTC-5](TRAINS.md#train-mbta-rotem-ctc-5) | 15 / 15 | Recorded | 2.7 |
| [NJT ALP-45DP](TRAINS.md#train-njt-alp-45dp) | 19 / 19 | Recorded | 4.0 |
| [NJT ALP-46](TRAINS.md#train-njt-alp-46) | 18 / 18 | Recorded | 3.0 |
| [NJT Arrow III](TRAINS.md#train-njt-arrow-iii) | 19 / 19 | Recorded | 1.1 |
| [NJT Multi-Level Cab Car](TRAINS.md#train-njt-multi-level-cab-car) | 20 / 20 | Recorded | 1.3 |
| [SD40-2 TTC](TRAINS.md#train-sd40-2-ttc) | 21 / 21 | Recorded | 2.7 |
| [Tri-Rail Rotem Bi-Level Cab Car](TRAINS.md#train-tri-rail-rotem-bi-level-cab-car) | 20 / 20 | Recorded | 3.2 |
| [Tri-Rail Rotem Bi-Level Palm Cloud](TRAINS.md#train-tri-rail-rotem-bi-level-palm-cloud) | 20 / 20 | Recorded | 2.7 |
