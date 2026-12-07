# KiCad sources — SGI Dial Box

`dialbox.kicad_sch` is the KiCad 7 schematic for the emulator. It is **generated**
by `gen_kicad.py` from the same pin map and BOM as `hardware/gen_schematic.py`
and `hardware/BOM.csv`, so the three never drift apart.

```sh
python3 gen_kicad.py        # rewrites dialbox.kicad_sch
```

Open it with KiCad 7+ or view it in the browser (KiCanvas, built into
Buildbook: *Schematics → KiCad*).

## What it contains

| Ref | Part | Qty |
|-----|------|-----|
| U1 | ESP32-DevKitC v4 | 1 |
| U2 | MAX3232CPE (RS-232, DCE) | 1 |
| U3 | PCF8574 (0x20 button expander) | 1 |
| U4 | 74AHCT125 (3V3 → 5V level shifter) | 1 |
| J1 | DE-9 female (DCE) | 1 |
| ENC1–8 | PEC11R-4215F-S0024 | 8 |
| D1–D8 | WS2812B 5 mm | 8 |
| R1–R24 | 10 kΩ (A/B/SW pull-ups) | 24 |
| R25–R26 | 4.7 kΩ (I²C pull-ups) | 2 |
| R27 | 100 Ω (T1OUT series) | 1 |
| R28–R29 | 1 kΩ (CTS/DCD) | 2 |
| R30 | 330 Ω (WS2812 data) | 1 |
| C1–C21 | 100 nF | 21 |
| C22 | 10 µF (3V3 bulk) | 1 |
| C23 | 470 µF (5V LED bulk) | 1 |

Nets are joined by name (`ENCn_A/B`, `BTNn`, `SDA/SCL`, `SGI_TX/RX`, `RS_TD/RD`,
`CTS/DCD`, `LED_Dn`, `+3V3`, `+5V`, `GND`). Power comes from USB.

## Board / 3D

There is no custom PCB: the electronics sit on a 50 × 35 mm perfboard plus a
DE-9 adapter (see `BOM.csv`). When a `.kicad_pcb` exists it can be added next to
this file and listed in the Buildbook `kicad/index.json` manifest; KiCanvas then
shows the board view too.
