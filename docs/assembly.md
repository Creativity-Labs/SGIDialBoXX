# Montaggio e collaudo

Questa guida copre la parte meccanica, il cablaggio e la messa in servizio. Per il progetto
elettrico completo (pin map, livelli RS-232, protocollo) vedi
[progetto-dialbox-sgi.md](progetto-dialbox-sgi.md).

---

## 0. Attrezzi e materiali

- Saldatore a stagno, stagno, guaina termorestringente
- Pinza tronchesina, spellafili, cacciavite PH1 e brugola 2 mm
- Multimetro (continuità e tensione)
- Adattatore **USB-RS232** per il collaudo senza SGI
- Opzionale: saldatore a 200 °C con punta larga per gli inserti termici M3

Materiale completo: [hardware/BOM.csv](../hardware/BOM.csv).

---

## 1. Stampa del guscio

Seguire [enclosure/README.md](../enclosure/README.md). Riassunto:

| Parte | Qtà |
|---|---|
| `body_left.stl` | 1 |
| `body_right.stl` | 1 |
| `lid_left.stl` | 1 |
| `lid_right.stl` | 1 |
| `knob_petg.stl` | 8 |
| `knob_tpu.stl` | 8 |

> Per il **Mega 2560** usare la cartella `enclosure/stl_mega/`: corpo profondo 125 mm con
> standoff M3, stesso lid a 8 manopole + 8 LED.
| `fit_test.stl` | 1 (provino) |

Stampare **prima** il provino e verificare che il bushing M7 entri nel foro da 7,5 mm e
l'inserto M3 nel foro da 4,2 mm.

---

## 2. Cablaggio degli encoder

Ogni KY-040 ha 5 pin: `CLK` (A), `DT` (B), `SW`, `+`, `GND`. I nomi sono serigrafati sul
modulo; l'ordine fisico può variare tra produttori, **verificare sempre**.

Schema di colore consigliato per il fascio:

| Segnale | Colore | Destinazione |
|---|---|---|
| 3V3 | rosso | pin `+` di tutti i moduli |
| GND | nero | pin `GND` di tutti i moduli |
| A / CLK | bianco | GPIO della tabella |
| B / DT | verde | GPIO della tabella |
| SW | giallo | GPIO del pulsante |

| Encoder | A | B | Pulsante |
|---|---|---|---|
| ENC1 | GPIO32 | GPIO33 | PCF P0 |
| ENC2 | GPIO25 | GPIO26 | PCF P1 |
| ENC3 | GPIO27 | GPIO14 | PCF P2 |
| ENC4 | GPIO13 | GPIO4  | PCF P3 |
| ENC5 | GPIO18 | GPIO19 | PCF P4 |
| ENC6 | GPIO34 | GPIO35 | PCF P5 |
| ENC7 | GPIO36 | GPIO39 | PCF P6 |
| ENC8 | GPIO23 | GPIO15 | PCF P7 |

Note pratiche:

- Disposizione fisica **2×4**: ENC1–ENC4 fila superiore, ENC5–ENC8 fila inferiore (o secondo
  `DIAL_MAP`).
- I pin **SW non vanno all'ESP32**: finiscono su P0…P7 del PCF8574.
- Tenere il fascio **3V3/GND** comune e portarlo ai moduli con derivazioni corte.
- Saldare un **100 nF** tra `+` e `GND` su ogni modulo (opzionale ma consigliato).
- Lunghezza filo ~20 cm dal modulo alla scheda; intrecciare A/B con GND se il cavo supera 30 cm.
- GPIO34–39 sono **solo input**: nessun pull-up interno, usano i 10 k del modulo.

---

## 3. Scheda RS-232 (MAX3232)

Montare su perfboard 50 × 35 mm:

| MAX3232 | Collegamento |
|---|---|
| pin 11 `T1IN` | GPIO17 (UART2 TXD) |
| pin 12 `R1OUT` | GPIO16 (UART2 RXD) |
| pin 14 `T1OUT` | 100 Ω → DE-9 pin 3 (TD) |
| pin 13 `R1IN` | DE-9 pin 2 (RD) |
| pin 10 `T2IN` | 3V3 (tramite 10 k, o diretto) |
| pin 7 `T2OUT` | 1 k → DE-9 pin 5 (CTS) e 1 k → pin 8 (DCD) |
| pin 15 `GND` | GND |
| pin 16 `VCC` | 3V3 |

Condensatori: C1 tra 1–3, C2 tra 4–5, C3 da V+ a GND, C4 da V− a GND, C5 su VCC, C6 10 µF
di bulk sul 3V3.

> Usare la versione **MAX3232** (3,3 V) e condensatori da 0,1 µF. La versione "E" richiede 1 µF.

### 3.1 PCF8574 (8 pulsanti)

| PCF8574 | Collegamento |
|---|---|
| P0…P7 | SW di ENC1…ENC8 |
| SDA | GPIO21, pull-up 4,7 k a 3V3 |
| SCL | GPIO22, pull-up 4,7 k a 3V3 |
| VDD / GND | 3V3 / GND |
| A0–A2 | GND (indirizzo 0x20) |

I moduli KY-040 hanno già il pull-up da 10 k sul pin SW: il PCF legge 1 a pulsante aperto e 0
quando premuto. Il firmware configura i pin in ingresso scrivendo `0xFF` all'avvio.

### 3.2 LED RGB (8× WS2812B)

| Segnale | Collegamento |
|---|---|
| +5 V | tutti i LED, 470 µF vicino al primo |
| GND | tutti i LED |
| LED_DATA | 330 Ω → DIN del primo LED |
| catena | DOUT(i) → DIN(i+1) |

- I LED vanno **incollati sul lid sotto ogni manopola**, a 8,5 mm dal centro: restano dentro
  la cavità del corpo PETG.
- **ESP32**: tra GPIO12 e il primo DIN mettere un **74AHCT125** alimentato a 5 V
  (1A = GPIO12, 1Y → 330 Ω → DIN, 1OE = GND; i 3,3 V del GPIO non sono affidabili per un
  WS2812 a 5 V).
- **Mega**: D30 diretto, logica già a 5 V.
- Assorbimento: 8 LED al 38 % ≈ 180 mA; usare un alimentatore 5 V/1,5 A.

### 3.3 Variante PEC11R

Al posto dei moduli KY-040 si possono usare encoder **PEC11R-4215F-S0024** (24 detent,
pulsante momentaneo, 6 mm D, 15 mm, M7 × 0,5). Sono passivi: A/B/C + SW1/SW2.
C e SW1 a GND; A/B ai GPIO con 10 k a 3V3 (5 V sul Mega) e 100 nF a GND; SW2 al PCF8574
(o diretto su D22…D29 sul Mega) con 10 k di pull-up. I pin sono passo 2,0 mm: saldare fili
o usare una basetta dedicata. Dettagli e collaudo: [pec11r.md](pec11r.md).

Il connettore DE-9 è **femmina** e va montato dal lato interno del pannello posteriore, con la
flangia contro la parete. Il taglio è 17 × 9,8 mm, i fori a ±12,7 mm.

### Pinout DE-9 (DCE)

| Pin | Segnale | Note |
|---|---|---|
| 1 | NC | |
| 2 | RD | ingresso dal SGI (TD host) |
| 3 | TD | uscita verso il SGI (RD host) |
| 4 | RTS | non usato |
| 5 | CTS | tenuto alto |
| 6 | NC | |
| 7 | SG | GND |
| 8 | DCD | tenuto alto |
| 9 | DTR | non usato |

---

## 4. Alimentazione

```
USB 5 V ──> DevKitC (5V) ──> 3V3 ──> encoder + MAX3232
```

- Alimentatore USB 5 V / 1 A dedicato, oppure USB del PC **solo per banco**.
- Non alimentare contemporaneamente dal SGI e dal PC: loop di massa.
- Consumo misurato atteso: **< 150 mA** (Wi-Fi disattivato nel firmware).

---

## 5. Montaggio nel guscio

1. Inserire i 4 inserti M3 nei boss (2 per metà del corpo).
2. Unire le due metà del corpo: colla sulle facce di giunzione, infilare il tenone nella
   mortasa, allineare il bordo e lasciar asciugare. Il passaggio cavi al centro resta aperto.
3. Montare gli 8 encoder sul coperchio: bushing dal lato esterno, dado dal lato interno, PCB
   tra le nervature. Unire le due metà del lid con i due perni ciechi.
4. Incollare gli 8 LED WS2812B sul lid sotto le manopole e saldare la catena 5V/GND/DIN→DOUT.
   Sull'ESP32 aggiungere il 74AHCT125 tra GPIO12 e il primo DIN.
5. Fissare PCF8574 e perfboard MAX3232 nelle rispettive baie.
6. Fissare il DE-9 dal lato interno del pannello posteriore.
7. **ESP32**: appoggiare la DevKitC nella culla (USB verso il foro posteriore) e fissarla con
   la fascetta. **Mega**: avvitare la scheda sui 4 standoff M3 del corpo `stl_mega` (USB e jack
   verso l'apertura posteriore).
8. Collegare i fasci encoder, i pulsanti e i LED secondo le tabelle.
9. **Prima di chiudere**, eseguire i test T1–T2 (sotto).
10. Appoggiare il coperchio sul bordo inclinato e avvitare le 4 viti M3 × 12.
11. Infilare gli 8 corpi PETG sull'albero D lasciando **1,5 mm** tra bordo e lid; la svasatura
    Ø8,6 deve accogliere il cannotto M7, il grano M3 va serrato a ~6,5 mm dal fondo (sul perno,
    non sul cannotto). Premere le calotte TPU.
12. **Prova click:** premere il perno nudo con un cacciavite (deve scattare), poi con la
    manopola montata. Se non scatta, alzare la manopola di 0,5 mm e riserrare il grano.

---

## 6. Collaudo

### T1 — Encoder (senza RS-232)

1. `TEST_MODE 1` in `config.h`, caricare, aprire il monitor USB a **115200**.
2. Girare una manopola per volta.
3. Atteso: `raw` +4 per scatto, `detent` +1; senso orario = incremento. Se invertito,
   cambiare `DIAL_SIGN` per quel canale.
4. All'accensione i LED fanno uno sweep arcobaleno; girando una manopola il LED corrispondente
   cambia colore.

### T2 — RS-232 (senza SGI)

1. `TEST_MODE 2`, caricare.
2. Collegare un adattatore USB-RS232 al DE-9 con cavo **diritto**.
3. Lanciare:

   ```bash
   python3 tools/sgi_dialbox_monitor.py --port /dev/tty.usbserial-XXXX
   ```

4. Atteso: un report `dial 0` ogni 100 ms, con delta ±1 e posizione in rampa.
5. Multimetro su TD-GND: circa ±5 V (mark/space).

### T3 — Protocollo

```bash
python3 tools/sgi_dialbox_monitor.py --selftest
python3 tools/sgi_dialbox_monitor.py --port /dev/tty.usbserial-XXXX --init
```

Il primo comando verifica il decoder senza hardware; il secondo invia `20 50 00 FF` e mostra i
report iniziali e i movimenti.

### T4 — SGI

1. `TEST_MODE 0`, cavo diritto sulla porta seriale SGI (DE-9 o Mini-DIN-8 + adattatore).
2. `showprods eoe.sw.optinput` → il driver deve risultare installato.
3. System Manager → Hardware and Devices → **Serial Devices** → Add → **Dial Box**.
4. Device: `/dev/dials`.
5. Aprire un'applicazione con supporto dial (o il demo IRIX) e girare le manopole.

### T5 — Stress

- Tutte e 8 le manopole insieme per 30 s: nessun conteggio perso.
- Tutti gli 8 pulsanti insieme: 8 eventi, nessuna raffica anomala.
- Scollegare/ricollegare il cavo a box acceso: il flusso riparte al prossimo init.

---

## 7. Troubleshooting

| Sintomo | Causa probabile | Rimedio |
|---|---|---|
| Nessun report sul monitor | TX/RX invertiti o cavo null-modem | verificare pin 2/3 e usare cavo diritto |
| Il monitor vede solo byte `0x00`/`0xFF` | baud errato o livello RS-232 assente | 9600 8N1, misurare TD-GND |
| Una manopola va al contrario | fase A/B invertita | `DIAL_SIGN = -1` per quel canale |
| Log: `PCF8574 ... NOT FOUND` | indirizzo o pull-up I2C | 0x20, 4,7 k su SDA/SCL, GND comune |
| LED spenti o colori casuali | dati 3,3 V / catena invertita | 74AHCT125 sull'ESP32, DIN→DOUT in ordine |
| Salta conteggi | rimbalzi o RC insufficiente | aggiungere 100 nF sul modulo, controllare GND |
| Pulsante sempre premuto | SW scambiato con GND | verificare il pin `SW` del modulo |
| La SGI non vede il dial box | driver/porta non configurati | `eoe.sw.optinput`, Serial Devices → Dial Box |
| La SGI riceve ma non si muove nulla | la SGI non invia l'init | controllare con un sniffer i byte in arrivo |
| USB non riconosciuta | cavo solo-carica o driver | usare cavo dati, controllare `/dev/tty.usbserial-*` |

---

## 8. Manutenzione

- Aggiornamento firmware: aprire il guscio (4 viti) e collegare la USB; in alternativa
  prevedere un foro per la USB sul fondo (non incluso).
- Pulizia manopole: aria compressa, senza solventi.
- Se una manopola si allenta: serrare il grano M3; non stringere su un albero in plastica.
