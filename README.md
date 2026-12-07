# SGI Dial Box — 8× PEC11R + 8 RGB su ESP32 / Mega 2560

Emulatore del **dial and button box Silicon Graphics**: otto encoder PEC11R-4215F-S0024 (o moduli KY-040) con pulsante e otto LED RGB WS2812B, lette da un ESP32 (o Arduino Mega 2560), presentate a una
workstation SGI su **RS-232 9600 8N1** con il protocollo originale (`0x30+d` + posizione assoluta 16 bit big-endian, pulsanti `0xC0/0xE0`).

Il repository contiene tutto il necessario: schema elettrico, firmware, guscio stampabile in
3D (sorgente 3MF + STL), BOM e tool di test del protocollo.

![Dial box assemblato](enclosure/renders/assembled.png)

> **Istruzioni online:** [Buildbook — Dial Box SGI](https://creativity-labs.github.io/buildbook/planner.html?build=dialbox-sgi)
> · [assy.drkz.org](https://assy.drkz.org/planner.html?build=dialbox-sgi)
> · **Release:** [v0.4 — STL, 3MF, BOM](https://github.com/Creativity-Labs/SGIDialBoXX/releases/tag/v0.4)
> · **STL:** [enclosure/stl](enclosure/stl/) · **BOM:** [hardware/BOM.csv](hardware/BOM.csv)
>
> **English summary** — An 8-dial SGI dial box emulator with 8 RGB LEDs. ESP32 (PCF8574
> buttons) or Arduino Mega 2560 (direct buttons, Serial1), MAX3232 RS-232 with the original
> Danaher/SGI protocol, WS2812B colour per dial. Includes schematic, two-board firmware,
> printable parametric enclosure and a protocol monitor. Documentation is in Italian.

---

## Stato

| Parte | Stato |
|---|---|
| Schema elettrico | ✅ rev A — [schematic.svg](hardware/schematic.svg) |
| Carrier ESP32 KiCad | ✅ rev A — schema + PCB 2 strati, ERC/DRC 0 · [hardware/kicad](hardware/kicad/) |
| Firmware | ✅ compila per Mega 2560 (arduino-cli) e per ESP32 (syntax check) |
| Guscio 3D | ✅ guscio 108 × 180 × 33 + coperchio + manopole PETG/TPU (sorgente 3MF) |
| Validazione su SGI reale | ⏳ da fare — piano di test in [docs/assembly.md](docs/assembly.md) |

> **rev D** — guscio 108 × 180 × 33 mm dal 3MF, manopole PETG/TPU, buildbook allineato.
> La validazione finale richiede hardware e una macchina SGI (o un adattatore USB-RS232).

---

## Caratteristiche

- 8 manopole → dial SGI 0–7, 8 pulsanti → button 0–7.
- 8 LED RGB WS2812B: il colore segue la posizione del dial, flash bianco sul pulsante.
- **Posizioni assolute**, non delta: un pacchetto perso non desincronizza il flusso.
- Due piattaforme: **ESP32** (8 encoder + PCF8574 + 8 LED) e **Mega 2560** (tutto diretto,
  Serial1, 5 V — più semplice con gli adattatori RS-232).
- Nessun componente esotico: ESP32/Mega, MAX3232, 8 PEC11R, 8 WS2812B, passivi. **50–75 €**.
- Disposizione **2 colonne × 4 righe incassata**, come la foto di riferimento: guscio
  **108 × 180 × 33 mm**, pozzetto manopole protetto dal bordo e aperture laterali da 10 mm.
- Manopole Ø40 in due pezzi: **mozzo PETG translucido** (light guide) + **anello TPU** morbido;
  il WS2812B sta sotto la manopola, a 16,5 mm dal centro dell’encoder.
- Tre modalità di bring-up: console encoder, generatore seriale, monitor Python.
- Firmware senza Wi-Fi (disattivato), watchdog e LED di stato.

---

## Varianti encoder

| Variante | Quando |
|---|---|
| **PEC11R (build attuale)** | encoder nudo 24 detent + pulsante, 6 mm D, M7 × 0,5; pull-up esterni |
| **KY-040 (alternativa)** | modulo pronto con pull-up e PCB; stesso firmware, pin SW al PCF |

- [Guida variante PEC11R](docs/pec11r.md)
- [Schema PEC11R](hardware/schematic_pec11r.svg)
- [BOM](hardware/BOM.csv) — PEC11R, passivi, stampa e minuteria

---

## Carrier ESP32 — KiCad

La scheda di controllo è in [hardware/kicad](hardware/kicad/): progetto **KiCad 10** con schema
elettrico, **PCB a due strati**, librerie locali (`SGI.kicad_sym`, `SGI.pretty`) e distinta
della carrier. ERC e DRC con controllo di parità schema/PCB: **0 errori, 0 violazioni**
([report](hardware/kicad/VERIFICA.md)).

| Schema elettrico — rev A | Layout PCB — rev A |
|---|---|
| [![Schema elettrico del carrier](hardware/renders/kicad_schematic.png)](hardware/kicad/SGI-Carrier.kicad_sch) | [![Layout del PCB](hardware/renders/kicad_layout.png)](hardware/kicad/SGI-Carrier.kicad_pcb) |

**Vista interattiva** (zoom, pan, click sui componenti, download dei sorgenti):

- [buildbook — Dial Box SGI](https://creativity-labs.github.io/buildbook/planner.html?build=dialbox-sgi) → scheda **Schematics → KiCad**
- [assy.drkz.org](https://assy.drkz.org/planner.html?build=dialbox-sgi) → scheda **Schematics → KiCad**

| Cosa | Dove |
|---|---|
| Progetto KiCad, simboli e footprint | [hardware/kicad/](hardware/kicad/) — `SGI-Carrier.kicad_pro/.kicad_sch/.kicad_pcb`, `SGI.kicad_sym`, `SGI.pretty/` |
| Distinta della carrier | [carrier-BOM.csv](hardware/kicad/carrier-BOM.csv) |
| Connettori J1…J14, note di montaggio | [hardware/kicad/README.md](hardware/kicad/README.md) |
| Verifica ERC/DRC e prove | [hardware/kicad/VERIFICA.md](hardware/kicad/VERIFICA.md), [final-erc.txt](hardware/kicad/final-erc.txt), [final-drc.txt](hardware/kicad/final-drc.txt) |

Il DB-9, il DevKitC ESP32, gli otto PEC11R e i pixel restano **fuori** dalla carrier: si
collegano con cavetti ai connettori J1…J14. La carrier è pensata per il cablaggio ESP32 a 3,3 V;
la variante Mega 2560 usa lo stesso schema logico ma un cablaggio diretto a 5 V.

---

## Struttura del repository

```
dialbox-sgi/
├── docs/
│   ├── progetto-dialbox-sgi.md   # progetto elettrico, pin map, protocollo, test
│   ├── pec11r.md                 # variante encoder PEC11R (pull-up, pinout, click)
│   └── assembly.md               # montaggio meccanico, cablaggio, collaudo
├── hardware/
│   ├── schematic.svg  schematic.png      # KY-040 alternative
│   ├── schematic_pec11r.svg              # variante PEC11R
│   ├── led_chain.svg  led_chain.png      # 8× WS2812B
│   ├── architettura.svg  architettura.png
│   ├── BOM.csv
│   ├── gen_schematic.py
│   ├── kicad/                    # progetto KiCad 10: schema, PCB, librerie, ERC/DRC
│   └── renders/                  # anteprime PNG (schema, LED, architettura, KiCad)
├── enclosure/
│   ├── 3mf/                      # sorgente CAD (SGI-DialBox-10mm-aperture-laterali.3mf)
│   ├── stl/                      # shell, cap, knob_boss, knob_grip (coordinate di assieme)
│   ├── renders/                  # render assieme ed esploso
│   └── README.md                 # settaggi di stampa e montaggio
├── firmware/dialbox_sgi/         # sketch Arduino ESP32
└── tools/sgi_dialbox_monitor.py  # decoder + monitor del protocollo
```

---

## Avvio rapido

### 1 · Hardware

- Distinta componenti: [hardware/BOM.csv](hardware/BOM.csv)
- Carrier ESP32 (schema + PCB KiCad): [hardware/kicad/](hardware/kicad/)
- Schema: [KY-040](hardware/schematic.svg) · [PEC11R](hardware/schematic_pec11r.svg) · [LED](hardware/led_chain.svg) · [anteprima PNG](hardware/renders/schematic.png)
- Architettura: [hardware/architettura.svg](hardware/architettura.svg)
- Versione Mega: **case esterno** (il guscio da 33 mm non contiene una Mega) · pin map sotto

Pin map (ESP32-WROOM-32, 38 pin):

| Encoder | A / CLK | B / DT | Pulsante |
|---|---|---|---|
| ENC1 | GPIO32 | GPIO33 | PCF P0 |
| ENC2 | GPIO25 | GPIO26 | PCF P1 |
| ENC3 | GPIO27 | GPIO14 | PCF P2 |
| ENC4 | GPIO13 | GPIO4  | PCF P3 |
| ENC5 | GPIO18 | GPIO19 | PCF P4 |
| ENC6 | GPIO34 | GPIO35 | PCF P5 |
| ENC7 | GPIO36 | GPIO39 | PCF P6 |
| ENC8 | GPIO23 | GPIO15 | PCF P7 |

UART2: **TX = GPIO17**, **RX = GPIO16**. I2C (PCF8574 a 0x20): **SDA = GPIO21**, **SCL = GPIO22**.
LED WS2812: **GPIO12** (via 74AHCT125). LED di stato: GPIO2.

### Variante Arduino Mega 2560

| Funzione | Pin Mega |
|---|---|
| 8 encoder A/B | **A0…A15** (PORTF + PORTK, polling Timer1 a 4 kHz) |
| 8 pulsanti | **D22…D29** (pull-up interni) |
| LED WS2812 | **D30** (5 V, diretto) |
| RS-232 | **Serial1: TX1 D18, RX1 D19** |
| LED di stato | D13 |

Nessun PCF8574: il Mega ha abbastanza GPIO e lavora a 5 V, quindi MAX3232 e WS2812 si
collegano direttamente. Vedi [docs/progetto-dialbox-sgi.md](docs/progetto-dialbox-sgi.md#32-variante-arduino-mega-2560).

### 2 · Firmware

Aprire `firmware/dialbox_sgi/dialbox_sgi.ino` con Arduino IDE 2.x, scheda **ESP32 Dev Module**,
oppure PlatformIO:

```bash
pio run -d firmware -e esp32dev
pio run -d firmware -e megaatmega2560
```
In [`config.h`](firmware/dialbox_sgi/config.h):

```c
#define TEST_MODE 0   // 0 = dial box, 1 = console encoder, 2 = generatore RS-232
```

### 3 · Test senza SGI

```bash
python3 -m pip install -r tools/requirements.txt
python3 tools/sgi_dialbox_monitor.py --selftest          # decoder, nessun hardware
python3 tools/sgi_dialbox_monitor.py --port /dev/tty.usbserial-XXXX --init
```

### 4 · Guscio

Vedi [enclosure/README.md](enclosure/README.md): parti, settaggi di stampa, materiale e
montaggio. Il modello è parametrico: `python3 enclosure/build_enclosure.py`.

### 5 · Collegamento alla SGI

1. Cavo **DE-9 maschio-maschio diritto** (non null-modem) verso la porta seriale.
2. Su IRIX: `showprods eoe.sw.optinput` per verificare il driver.
3. System Manager → Hardware and Devices → **Serial Devices** → Add → **Dial Box**.
4. Device: `/dev/dials`.

---

## Protocollo SGI in breve

| Direzione | Byte | Significato |
|---|---|---|
| host → box | `20 50 00 FF` | inizializzazione |
| box → host | `0x30 + d` `HH` `LL` | dial `d`, posizione assoluta int16 BE |
| box → host | `0xC0 + n` | pulsante `n` premuto |
| box → host | `0xE0 + n` | pulsante `n` rilasciato |

Esempio: `30 00 00` = dial 0 a 0; `33 FF FF` = dial 3 a −1.

Dettagli, fonti e note di reverse engineering: [docs/progetto-dialbox-sgi.md](docs/progetto-dialbox-sgi.md#1-cosa-emuliamo-il-protocollo-sgi).

---

## Documentazione

- [Progetto elettrico e protocollo](docs/progetto-dialbox-sgi.md) — pin map, RS-232, alimentazione, test
- [Montaggio e collaudo](docs/assembly.md) — passo-passo meccanico ed elettrico
- [Guscio 3D](enclosure/README.md) — stampa, tolleranze, personalizzazione

---

## Sicurezza

- Il box è **DCE**: cavo diritto, **mai** un null-modem.
- Non collegarsi alle vecchie porte SGI "powered" (pin 1/3/9 a ±12 V/+5 V).
- Encoder: **3,3 V** sull'ESP32, **5 V** sul Mega.
- WS2812B a 5 V; sull'ESP32 serve un level shifter **74AHCT125** sul dati.
- Non usare un modulo **WROVER** (GPIO16/17 occupati dalla PSRAM).
- Prima del primo collegamento alla SGI, verificare i livelli con un adattatore USB-RS232.

---

## Licenza

[MIT](LICENSE) — il progetto è fornito così com'è, senza garanzie. I riferimenti al protocollo
SGI sono documentazione pubblica; "Silicon Graphics" e "IRIX" sono marchi dei rispettivi owner.

## Riferimenti

- Protocollo dial box SGI (lettore funzionante `eventio.py`): <https://web.archive.org/web/20071001121945/http://www.ysbl.york.ac.uk/~emsley/coot/mbox-2004-2005/att-0547/eventio.py>
- Sun `bd(7M)`, stessa famiglia DLS80: <https://docs.oracle.com/cd/E19455-01/816-3330/6m9kamh4n/index.html>
- Pinout DLS80-1022 / SN-921: <https://yehar.com/blog/?p=3471>
- SGI Serial Ports (pinout, livelli): <https://erikarn.github.io/sgi/hardware/doc/serial_ports.pdf>
