# Dial box SGI su ESP32 — 8 encoder PEC11R → RS-232

**Stato:** rev D (schema + firmware + guscio 3D dal 3MF, da validare su hardware)
**Data:** 2026-12-07

> Guscio stampabile: [enclosure/README.md](../enclosure/README.md) · Montaggio e collaudo:
> [assembly.md](assembly.md)

## 0. Obiettivo e assunzione

Costruire una periferica che un Silicon Graphics (Indy, Indigo2, O2, Octane, …) veda come un
**Dial Box SGI**: otto encoder con pulsante (PEC11R; alternative: moduli KY-040), letti da un ESP32, presentati su
una porta seriale RS-232 a **9600 8N1** con il protocollo originale SGI.

> Assunzione: "simulare una periferica RS-232 per Silicon Graphics" = emulare il *dial box*
> (Danaher DLS80 / SGI 9980992), non una generica seriale ASCII. Se serviva altro (terminal,
> stampante, Spaceball), l'impianto elettrico resta valido e cambia solo il firmware.

Con 8 encoder si popolano tutti gli 8 dial previsti; gli 8 pulsanti integrati emulano i
bottoni 0–7. Gli altri 24 bottoni del button box restano a zero.

---

## 1. Cosa emuliamo: il protocollo SGI

Il dial box SGI è lo stesso hardware del SunDials/IBM 6094-010 (Danaher DLS80-1022): otto
encoder ottici, DE-9 RS-232, 9600 8N1, nessun flow control. Il flusso è stato ricostruito da un
lettore funzionante (`eventio.py`, Coot) e combacia con la documentazione Sun `bd(7M)` per la
variante SunDials.

### 1.1 Frame sul filo

| Direzione | Byte | Significato |
|---|---|---|
| host → box | `20 50 00 FF` | inizializzazione |
| box → host | `0x30 + d` `HH` `LL` | dial `d` (0–7), **posizione assoluta** signed 16 bit **big-endian** |
| box → host | `0xC0 + n` | pulsante `n` premuto (0–31) |
| box → host | `0xE0 + n` | pulsante `n` rilasciato |

Esempi:

```
20 50 00 FF              init
30 00 00                 dial 0 = 0
30 00 01                 dial 0 = +1   (un detent in senso orario)
32 00 05                 dial 2 = +5
33 FF FF                 dial 3 = -1
35 FF FE                 dial 5 = -2
C3  E3                   pulsante 3 premuto / rilasciato
```

Punti importanti:

- **Non sono delta, sono posizioni assolute.** Il driver SGI calcola `delta = nuovo - vecchio`.
  Un report perso costa solo quel movimento, non desincronizza il flusso.
- La posizione è **signed 16 bit**: `FF FF` = −1, `FF FE` = −2.
- Il valore assoluto è clampato a ±32000 nel firmware: il driver non gestisce il wrap a 16 bit,
  quindi un overflow produrrebbe un salto enorme.
- `0x20` da solo è anche il byte di "initialized" in alcune varianti: per non rompere
  l'allineamento a 3 byte l'ACK è **disabilitato** di default (`SEND_INIT_ACK 0`).

### 1.2 Perché 9600 e non altro

Le porte SGI arrivano a 38400 baud, ma il dial box originale gira a 9600. A 9600 un report da
3 byte occupa 3,1 ms: otto manopole mosse insieme = 25 ms, ampiamente dentro il budget umano.

---

## 2. Architettura

![Architettura](../hardware/architettura.svg)

```
8× PEC11R ──16 segnali A/B──> ESP32/Mega ──UART──> MAX3232 ──DE-9 DCE──> SGI
     └──8 pulsanti──> PCF8574 ──I2C──┘ (solo ESP32)   ▲
8× WS2812B <──1 linea dati──────────────────────────┘
```

- **ESP32**: decodifica in quadratura via interrupt, protocollo SGI, I2C verso il PCF8574.
- **PCF8574**: legge gli 8 pulsanti integrati e li riporta via I2C, così 8 encoder (16 pin)
  restano possibili sull'ESP32 classico.
- **MAX3232**: converte 3,3 V ↔ ±5,5 V RS-232; il box si presenta come **DCE**, così un cavo
  DE-9 **diritto** lo collega alla porta DTE del SGI.
- **WS2812B**: 8 LED RGB in catena su una sola linea dati; il colore segue la posizione del
  dial, con flash bianco alla pressione del pulsante.
- **USB**: solo alimentazione e debug (UART0/Serial); il link SGI usa una UART dedicata, quindi
  si può tenere il monitor seriale aperto mentre il box è connesso alla workstation.

---

## 3. Mappa pin

MCU: **ESP32-DevKitC v4 / ESP32-WROOM-32, 38 pin**. Non usare moduli WROVER: GPIO16/17 sono
occupati dalla PSRAM.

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

| Funzione | Pin | Note |
|---|---|---|
| I2C SDA → PCF8574 | GPIO21 | 4,7 k pull-up |
| I2C SCL → PCF8574 | GPIO22 | 4,7 k pull-up |
| UART2 TXD → MAX3232 T1IN | GPIO17 | 9600 8N1 |
| UART2 RXD ← MAX3232 R1OUT | GPIO16 | |
| LED di stato | GPIO2 | LED onboard del DevKitC |
| UART0 (USB) | GPIO1/3 | debug/flash, non usare per il SGI |

Scelte e vincoli:

- **GPIO34–39** sono solo input e senza pull-up interno: funzionano perché i moduli KY-040
  hanno i 10 k onboard. Prevedere comunque 10 k di riserva sulla PCB per ENC6/ENC7.
- Evitati i pin di strapping critici: GPIO0 (boot), GPIO2 (solo LED, non input), GPIO5 (SDIO),
  GPIO12 (tensione flash). **GPIO15** è ENC8_B: se resta basso all'accensione si perde solo il
  log di boot, non il boot.
- GPIO6–11 sono la flash SPI: mai usarli.
- Gli 8 dial usano già tutti i pin disponibili; per un box a 16 dial servono due ESP32 o un
  secondo expander dedicato agli encoder.

### 3.1 PCF8574 (8 pulsanti)

| PCF8574 | Collegamento |
|---|---|
| P0…P7 | SW di ENC1…ENC8 |
| SDA / SCL | GPIO21 / GPIO22 + 4,7 k a 3V3 |
| VDD / GND | 3V3 / GND |
| A0–A2 | GND (indirizzo 0x20) |

I moduli KY-040 hanno già il pull-up da 10 k sul pin SW: il PCF8574 si configura in ingresso
scrivendo `0xFF`, quindi legge 1 a pulsante aperto e 0 a pulsante premuto.

### 3.2 Variante Arduino Mega 2560

Il Mega ha 54 GPIO e logica a 5 V: niente PCF8574, niente level shifter per i WS2812, e
Serial1 dedicata al MAX3232.

| Funzione | Pin Mega 2560 | Note |
|---|---|---|
| ENC1…ENC4 A/B | A0…A7 | PORTF |
| ENC5…ENC8 A/B | A8…A15 | PORTK |
| Pulsanti 1…8 | D22…D29 | PORTA, pull-up interni |
| WS2812 data | D30 | 5 V, diretto |
| RS-232 TXD → MAX3232 | D18 (TX1) | Serial1 |
| RS-232 RXD ← MAX3232 | D19 (RX1) | Serial1 |
| LED di stato | D13 | LED onboard |

- Gli encoder sono letti da un **Timer1 a 4 kHz** che legge `PINF` e `PINK` in un solo colpo:
  nessun bisogno di 16 interrupt.
- I pulsanti sono letti da `PINA`, attivi bassi.
- Il MAX3232 va alimentato a **5 V** (livelli TTL del Mega).
- Il guscio 108 × 180 × 33 mm è pensato per ESP32/PCB custom; la **Mega 2560** richiede un case
  esterno collegato dall'apertura laterale.
- **PEC11R**: foro del tubo da 7,2 mm, boccola M7 × 0,5 e dado in dotazione; quota di 1,5 mm
  tra mozzo e fondo del pozzetto (vedi [pec11r.md](pec11r.md)).

---

## 4. Encoder (PEC11R / KY-040)

### 4.1 Elettrico

- Alimentare i moduli a **3,3 V**, non a 5 V: i pull-up da 10 k del modulo portano i segnali a
  3,3 V e sono direttamente compatibili con l'ESP32.
- Ogni modulo ha già 10 k su CLK/DT/SW e 100 nF su CLK/DT: il filtro RC (~1 ms) è sufficiente
  per la mano umana.
- Consigliato un **100 nF** locale su ogni modulo e una massa stellata verso l'ESP32.
- Cavi più lunghi di 30 cm: twistare A/B con GND e aggiungere 100 Ω in serie sul lato ESP32.

### 4.2 Decodifica

Il firmware usa una macchina a stati a 4 fasi (tabella `QDEC`), con interrupt su **entrambi** i
fronti di A e B. Ogni transizione valida vale ±1; le transizioni invalide (rimbalzo) valgono 0 ma
aggiornano lo stato, così il decoder non resta bloccato.

Il KY-040 ha **20 detent per giro** e **4 fronti per detent** (80 fronti/giro). Con
`EDGES_PER_DETENT 4` il driver SGI riceve **1 conteggio per scatto**, che è il comportamento
atteso da una manopola. Per una risoluzione più fine mettere 1 (4 conteggi per scatto).

### 4.3 Senso di rotazione

Con A=CLK e B=DT, in senso orario A precede B: la tabella incrementa. Se una manopola gira al
contrario, mettere `-1` nel relativo elemento di `DIAL_SIGN[]` in `config.h`.

### 4.4 Nota sul "feel"

I KY-040 hanno scatti meccanici; i dial SGI originali sono ottici, liberi e senza fine corsa.
Per un feeling fedele usare encoder **senza detent** (varianti ALPS/Bourns senza scatto) o
ottici/magnetici: l'elettronica e il firmware non cambiano.

---

### 4.5 Variante PEC11R

Il build attuale usa encoder nudi **Bourns PEC11R-4215F-S0024** (i moduli KY-040 sono l’alternativa):
24 detent, pulsante momentaneo (corsa 0,5 mm, ~6 N), albero 6 mm D da 15 mm, boccola M7 × 0,5.
Sono passivi: A/B/C + SW1/SW2; C e SW1 a GND, A/B ai GPIO, SW2 al PCF8574 (o diretto sul Mega),
con pull-up 10 k e 100 nF su A/B. Il firmware non cambia (`EDGES_PER_DETENT 4` → 24 conteggi/giro).
Guida completa: [pec11r.md](pec11r.md).

---

## 5. Interfaccia RS-232

### 5.1 Lato SGI

La porta DE-9 SGI è **DTE** e ha un pinout diverso da quello PC (pin 2 = TD, pin 3 = RD).
Il nostro box è **DCE**, quindi un cavo **diritto** maschio-maschio funziona senza incroci.

| DE-9 | Segnale SGI (DTE) | Nostro box (DCE) | Collegamento |
|---|---|---|---|
| 1 | NC | — | — |
| 2 | TD (host → device) | RD (input) | MAX3232 R1IN |
| 3 | RD (device → host) | TD (output) | MAX3232 T1OUT via 100 Ω |
| 4 | RTS (host → device) | — | non usato |
| 5 | CTS (device → host) | CTS (output) | MAX3232 T2OUT via 1 k |
| 6 | NC | — | — |
| 7 | SG | GND | massa |
| 8 | DCD (device → host) | DCD (output) | MAX3232 T2OUT via 1 k |
| 9 | DTR (host → device) | — | non usato |

CTS e DCD sono asseriti collegando T2IN a GND. Il trasmettitore inverte e genera una tensione positiva su T2OUT, da verificare al banco prima di collegare la workstation.
RTS/DTR del host restano aperti: non servono al dial box.

> **Cavo:** DE-9 maschio-maschio **diritto**. Un null-modem (che scambia 2/3) non funziona.
> Etichettare il cavo.

### 5.2 Livelli elettrici

| Porta SGI | Livello | Compatibilità |
|---|---|---|
| EIA-232 (DB-9, R2300/IP4-6) | ±12 V | MAX3232 ±5,5 V ok (soglie ±3 V) |
| EIA-423 (Indy, Indigo2) | −9/+9 V | MAX3232 ±5,5 V ok (soglie ±3 V) |
| EIA-422 (differenziale) | 0/+5 V | **non** compatibile: usare il modo EIA-232/423 |

Non collegare il box alle vecchie porte "powered" IRIS 4D: lì i pin 1/3/9 portano ±12 V e +5 V.

### 5.3 Indy / Indigo2: adattatore Mini-DIN-8

Per le porte Mini-DIN-8 serve l'adattatore SGI (X5-9to8) o un cavo fatto così:

| Mini-DIN-8 | Segnale | DE-9 |
|---|---|---|
| 1 | DTR | 9 |
| 2 | CTS | 5 |
| 3 | TD | 2 |
| 4 | SG | 7 |
| 5 | RD | 3 |
| 6 | RTS | 4 |
| 7 | DCD | 8 |
| 8 | SG | 7 |

### 5.4 MAX3232

- Alimentato a **3,3 V**: ingressi TTL compatibili con l'ESP32, uscite ±5,5 V.
- Versioni consigliate: MAX3232C (condensatori 0,1 µF). Le versioni "E" vogliono 1 µF.
- Cinque condensatori: C1 tra pin 1–3, C2 tra 4–5, C3 da V+ a GND, C4 da V− a GND,
  C5 di decoupling su VCC. Aggiungere 10 µF di bulk sul 3V3.
- 100 Ω in serie su T1OUT e 1 k su CTS/DCD limitano le correnti verso il connettore.
- Opzionale: array TVS (es. PESD12VL1BA) su TD/RD per uso "da banco" con cavi lunghi.

---

## 6. Alimentazione

```
USB 5 V ──> U1 (5V/VIN) ──> 3V3 onboard ──> encoder, U2
```

- Consumo stimato: **< 450 mA** con gli 8 LED al 38 % (Wi-Fi e Bluetooth disattivati).
- Alimentatore USB 5 V/**1,5 A** dedicato: **non** alimentare dal SGI e dal PC contemporaneamente
  (loop di massa).
- Se si vuole isolamento galvanico: ISO7721 sul lato UART + DC-DC isolato 5V→5V (opzionale,
  utile solo con alimentazioni su prese diverse).

---

## 7. Protocollo: dettagli implementativi

### 7.1 Inizializzazione

All'accensione il box non trasmette nulla. Quando riceve il prefisso `20 50` (la
sequenza completa osservata è `20 50 00 FF`):

1. azzera i contatori assoluti (`ZERO_ON_INIT`);
2. invia la posizione corrente di tutti i dial (0 per tutti), così il baseline del driver
   coincide con quello del box;
3. da quel momento invia un report **solo quando una posizione cambia**.

Se il driver SGI non inviasse l'init, il primo report sarebbe comunque assoluto: il baseline del
driver parte da 0 e coincide con il nostro contatore azzerato al boot, a patto di non girare le
manopole prima che il driver apra la porta.

### 7.2 Pulsanti

`0xC0 + n` alla pressione, `0xE0 + n` al rilascio, con debounce di 15 ms. I pulsanti non hanno
stato "ripetuto": solo transizioni.

### 7.3 Trasmissione

- `SgiSerial.write()` blocca solo se il buffer TX è pieno (256 byte): con 9600 baud e otto
  manopole non si arriva mai al limite.
- Il tick dei dial è di 3 ms, quello dei pulsanti (I2C) di 5 ms.
- LED di stato: lampeggio a 1 Hz; nessun errore bloccante.

### 7.4 Configurazione

Tutto in `firmware/dialbox_sgi/config.h`:

| Macro | Default | Significato |
|---|---|---|
| `DIAL_MAP[8]` | 0…7 | encoder fisico → numero dial SGI |
| `DIAL_SIGN[8]` | +1 | inversione per manopola |
| `EDGES_PER_DETENT` | 4 | 4 = un conteggio per scatto |
| `ZERO_ON_INIT` | 1 | azzera i contatori all'init |
| `SEND_INIT_ACK` | 0 | invia `0x20` dopo l'init |
| `TEST_MODE` | 0 | 1 = console encoder, 2 = generatore RS-232 |

### 7.5 LED RGB

Otto WS2812B in catena, **uno sotto ogni manopola**:

- **Colore** = tonalità derivata dalla posizione assoluta del dial (`hue = pos * 4`), quindi
  cambiando la manopola il LED cambia colore.
- **Luminosità** = base 40/255, sale fino a 220/255 mentre la manopola si muove.
- **Pressione pulsante** = flash bianco di 250 ms.
- **Boot** = sweep arcobaleno di ~0,4 s.
- `LED_BRIGHTNESS 96` limita il globale al 38 %: 8 LED ≈ 180 mA invece di 480 mA.

Schema: [led_chain.svg](../hardware/led_chain.svg).

Il LED è inserito nel foro Ø5,6 a **16,5 mm** dal centro dell'encoder, sul fondo del pozzetto:
la luce entra nel mozzo PETG e si vede dalla fascia sotto l'anello TPU.

Cablaggio: `LED_DATA` → 330 Ω → DIN del primo LED; DOUT → DIN del successivo; 470 µF tra 5 V e
GND vicino al primo LED. Sul Mega `strip.show()` disabilita gli interrupt per ~0,25 ms ogni
33 ms: trascurabile per rotazioni manuali. Sull'ESP32 il dati a 3,3 V passa da un **74AHCT125** alimentato a 5 V;
sul Mega è già 5 V.

---

## 8. Test e messa in servizio (component-first)

### T1 — Encoder, da soli

1. Caricare il firmware con `TEST_MODE 1`.
2. Aprire il monitor USB a **115200**.
3. Girare una manopola per volta: la colonna `raw` deve cambiare di 4 unità per scatto e la
   colonna detent di 1. Verificare il senso di rotazione.

### T2 — UART + MAX3232, senza SGI

1. `TEST_MODE 2`: il firmware invia `dial 0` in rampa 0…20 e ritorno ogni 100 ms.
2. Collegare un adattatore USB-RS232 al DE-9 del box (cavo diritto).
3. `python3 tools/sgi_dialbox_monitor.py --port /dev/tty.usbserial-XXXX`
4. Devono comparire 10 report/s con `delta ±1` e `abs` crescente/decrescente.
5. Con un tester: su TD rispetto a GND devono esserci circa ±5 V (mark/space).

### T3 — Protocollo

```
python3 tools/sgi_dialbox_monitor.py --selftest
python3 tools/sgi_dialbox_monitor.py --port ... --init
```

Il primo comando verifica il decoder senza hardware; il secondo invia l'init e mostra i report
iniziali e i movimenti.

### T4 — Integrazione SGI

1. Cavo diritto sulla porta seriale SGI (DE-9 o Mini-DIN-8 + adattatore).
2. Su IRIX verificare il driver: `showprods eoe.sw.optinput`.
3. System Manager → Hardware and Devices → **Serial Devices** → Add → **Dial Box**
   (IRIX 6.3+); su versioni precedenti Port Setup → Connect.
4. Il device è `/dev/dials`.
5. Aprire un'applicazione che usa gli X Input dial (o `x_dialtest`/demo equivalente) e girare
   le manopole.

### T5 — Stress

- Girare tutte e otto le manopole insieme per 30 s: nessun conteggio perso, nessun blocco.
- Premere tutti gli 8 pulsanti insieme: 8 eventi, nessuna raffica anomala.
- Scollegare/ricollegare il cavo a box acceso: il flusso riparte dopo il prossimo init.

---

## 9. BOM e costi indicativi

Vedi [`hardware/BOM.csv`](../hardware/BOM.csv). Totale indicativo: **40–65 €** (guscio
stampato in casa).

| Voce | Costo |
|---|---|
| 8× PEC11R | 20–28 € |
| ESP32-DevKitC | 6–10 € |
| PCF8574 + pull-up (solo ESP32) | 1–3 € |
| 8× WS2812B + 74AHCT125 | 4–7 € |
| MAX3232 + passivi | 2–3 € |
| DE-9 + cavo | 4–6 € |
| Alimentatore USB | 4–6 € |
| Filamento guscio + manopole | 3–5 € |

---

## 10. Meccanica e guscio 3D

Il guscio riproduce la foto di riferimento: **2 colonne × 4 righe incassate** in una scatola
bassa, con pozzetto manopole protetto dal bordo e aperture laterali da 10 mm. Il modello è
ricavato dal 3MF `SGI-DialBox-10mm-aperture-laterali`; file e istruzioni:
[enclosure/README.md](../enclosure/README.md).

| Parte | Dimensioni (mm) | Note |
|---|---|---|
| shell | 108 × 180 × 33 | 8 tubi encoder, pozzetto manopole, aperture laterali 19 × 10 |
| cap | 108 × 180 × 4,8 | piastra 2,4 + bordo 2,4, 4 fori M3 |
| knob_boss | Ø20 × 7 | PETG translucido, light guide, foro Ø8 |
| knob_grip | Ø40 × 10 | TPU 95A, anello zigrinato che si tocca |

- Passo colonne **60 mm**, passo righe **43 mm**; manopola Ø40 → 20 mm tra le colonne,
  3 mm tra le righe. Le manopole stanno nel pozzetto e sono **a filo** con la faccia frontale
  (z = 35,4).
- Gli encoder si infilano **dal fondo** nei tubi: cannotto M7 × 0,5 attraverso il foro Ø7,2,
  dado interno; il perno resta nel pozzetto, verso l’alto.
- Il LED WS2812B sta in un foro Ø5,6 a **16,5 mm** dal centro dell’encoder, sotto la manopola.
- Il coperchio chiude i 4 boss angolari con viti M3 × 10 autofilettanti (pilota Ø2,6).
- Dietro i tubi restano **9,8 mm**: ESP32-WROOM nudo o PCB custom; la Mega 2560 va in un case
  esterno. Il DE-9 è un adattatore esterno collegato da un’apertura laterale.
- La manopola del 3MF è un pezzo unico, divisa a z = 10 mm in mozzo (PETG) e anello (TPU).
  Il foro Ø8 richiede una boccola 8→6 mm sul perno PEC11R da 6 mm.
- STL in coordinate di assieme: coperchio 0…4,8, guscio 2,4…35,4, manopole da 18,4.

---

## 11. Rischi e verifiche aperte

| Rischio | Verifica / mitigazione |
|---|---|
| Il driver IRIX usa un formato leggermente diverso | Il monitor mostra i byte grezzi: rifare il decode sul campo; il firmware isola la mappatura in `sendDial()` |
| L'host non manda l'init | Il primo report è assoluto e il contatore parte da 0: allineati se non si gira prima dell'apertura |
| Senso di rotazione invertito | `DIAL_SIGN` per canale, senza ricompilare tutto |
| Rimbalzi sui KY-040 | RC del modulo + debounce software; eventualmente 100 nF aggiuntivo |
| Rumorosità su cavi lunghi | twist A/B/GND, 100 Ω in serie, TVS opzionale |
| Alimentazioni diverse SGI/PC | usare un alimentatore USB dedicato o isolamento |
| PCF8574 non risponde | controllare indirizzo 0x20, pull-up 4,7 k su SDA/SCL e GND comune |
| WS2812 instabile sull'ESP32 | dati 3,3 V sotto soglia: aggiungere 74AHCT125 a 5 V |
| LED troppo luminosi / assorbimento | abbassare `LED_BRIGHTNESS` o usare 5 V/2 A |

---

## 12. Possibili estensioni

- **OLED 128×64** sul box per mostrare dial/posizioni (I2C, 2 pin).
- **Modalità USB HID**: lo stesso hardware diventa un controller per PC/Mac (8 knob + 8 tasti).
- **Doppia uscita**: RS-232 per SGI + USB CDC per debug contemporaneo.
- **Bridge verso l'emulatore IRIS** del workspace: la stessa trama può essere iniettata nella
  UART emulata, per provare il dial box senza una macchina SGI fisica.

---

## Riferimenti

- Protocollo SGI dial box (lettore funzionante): <https://web.archive.org/web/20071001121945/http://www.ysbl.york.ac.uk/~emsley/coot/mbox-2004-2005/att-0547/eventio.py>
- Sun `bd(7M)` — SunDials/SunButtons, stessa famiglia DLS80: <https://docs.oracle.com/cd/E19455-01/816-3330/6m9kamh4n/index.html>
- Pinout dial box DLS80-1022 / SN-921: <https://yehar.com/blog/?p=3471>
- SGI Serial Ports (pinout DB-9/Mini-DIN-8, livelli): <https://erikarn.github.io/sgi/hardware/doc/serial_ports.pdf>
- Indy Owner's Guide, tabella adattatore SGI: <http://www.sgistuff.net/hardware/systems/documents/007-9804-060-indy.pdf>
- Dial Box Installation Guide (IRIX): <https://bukosek.si/hardware/collection/sgi-dials-and-buttons/sgi-dial-and-button-box-installation-guide.pdf>
