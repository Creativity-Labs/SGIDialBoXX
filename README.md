# SGI Dial Box — 8× KY-040 su ESP32

Emulatore del **dial and button box Silicon Graphics**: otto manopole KY-040 con pulsante
integrato, lette da un ESP32, presentate a una workstation SGI su **RS-232 9600 8N1** con il
protocollo originale (`0x30+d` + posizione assoluta 16 bit big-endian, pulsanti `0xC0/0xE0`).

Il repository contiene tutto il necessario: schema elettrico, firmware, guscio stampabile in
3D con sorgente parametrico, BOM e tool di test del protocollo.

![Dial box assemblato](enclosure/renders/assembled.png)

> **English summary** — An 8-knob SGI dial box emulator. An ESP32 reads six KY-040 encoders
> and drives a MAX3232 RS-232 line with the original Danaher/SGI serial protocol. The repo
> includes the schematic, reference firmware, a printable parametric enclosure (STL + Python
> source) and a protocol monitor. Documentation is in Italian.

---

## Stato

| Parte | Stato |
|---|---|
| Schema elettrico | ✅ rev A — [schematic.svg](hardware/schematic.svg) |
| Firmware | ✅ reference, syntax check nei tre `TEST_MODE` |
| Guscio 3D | ✅ STL in due metà + sorgente parametrico (non ancora stampato) |
| Validazione su SGI reale | ⏳ da fare — piano di test in [docs/assembly.md](docs/assembly.md) |

> **v0.1** — progetto completo, verificato staticamente (schema, self-test del decoder,
> mesh watertight). La validazione finale richiede hardware e una macchina SGI (o un
> adattatore USB-RS232).

---

## Caratteristiche

- 8 manopole → dial SGI 0–7, 8 pulsanti → button 0–7.
- **Posizioni assolute**, non delta: un pacchetto perso non desincronizza il flusso.
- Nessun componente esotico: ESP32 DevKitC, MAX3232, PCF8574, 8 KY-040, passivi. **40–65 €**.
- Guscio a cuneo 264 × 85 × 63 mm stampato in due metà, inclinazione 15°, viti M3.
- Tre modalità di bring-up: console encoder, generatore seriale, monitor Python.
- Firmware senza Wi-Fi (disattivato), watchdog e LED di stato.

---

## Struttura del repository

```
dialbox-sgi/
├── docs/
│   ├── progetto-dialbox-sgi.md   # progetto elettrico, pin map, protocollo, test
│   └── assembly.md               # montaggio meccanico, cablaggio, collaudo
├── hardware/
│   ├── schematic.svg  schematic.png
│   ├── architettura.svg  architettura.png
│   ├── BOM.csv
│   └── gen_schematic.py
├── enclosure/
│   ├── build_enclosure.py        # sorgente parametrico (body / lid / knob)
│   ├── stl/                      # body_left/right  lid_left/right  knob  fit_test
│   ├── renders/
│   └── README.md                 # settaggi di stampa e montaggio
├── firmware/dialbox_sgi/         # sketch Arduino ESP32
└── tools/sgi_dialbox_monitor.py  # decoder + monitor del protocollo
```

---

## Avvio rapido

### 1 · Hardware

- Distinta componenti: [hardware/BOM.csv](hardware/BOM.csv)
- Schema: [hardware/schematic.svg](hardware/schematic.svg) · [anteprima PNG](hardware/renders/schematic.png)
- Architettura: [hardware/architettura.svg](hardware/architettura.svg)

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
LED di stato: GPIO2.

### 2 · Firmware

Aprire `firmware/dialbox_sgi/dialbox_sgi.ino` con Arduino IDE 2.x, scheda **ESP32 Dev Module**,
oppure `pio run -d firmware` con PlatformIO.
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
- Alimentare gli encoder a **3,3 V**, non a 5 V.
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
