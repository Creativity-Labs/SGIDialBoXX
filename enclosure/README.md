# Guscio 3D — SGI Dial Box (2×4 incassato)

Planner di montaggio: [Buildbook](https://creativity-labs.github.io/buildbook/planner.html?build=dialbox-sgi).

| | |
|---|---|
| ![Assemblato](renders/assembled.png) | ![Esploso](renders/exploded.png) |

## Cosa c'è nella scatola

- **108 × 180 × 33 mm** (senza manopole), 2 colonne × 4 righe.
- Otto pozzetti con tubo porta-encoder Ø26,8 / Ø22 mm; gli encoder si infilano **dal fondo**,
  il cannotto M7 esce sul fondo del pozzetto e il perno resta nel pozzetto.
- Manopole **Ø40 × 17 mm**, incassate: il bordo superiore del guscio fa da protezione e le
  **aperture laterali da 10 mm** lasciano passare le dita.
- Otto fori LED Ø5,6 a **16,5 mm** dal centro di ogni encoder.
- Quattro boss angolari con pilota Ø2,6 per viti M3 autofilettanti; il coperchio chiude il fondo.
- Aperture laterali 19 × 10 mm per il cavo RS-232 e il passaggio dei fili.

**Assieme:** 108 × 180 × 35,4 mm (coperchio 0…4,8, guscio 2,4…35,4). Le manopole sono **a filo** con la faccia frontale, non sporgono.

## Parti da stampare

| File | Qtà | Materiale | Descrizione |
|---|---|---|---|
| [`stl/shell.stl`](stl/shell.stl) | 1 | PETG | guscio 108 × 180 × 33 mm · 8 tubi encoder, pozzetto manopole, aperture laterali |
| [`stl/cap.stl`](stl/cap.stl) | 1 | PETG | coperchio 108 × 180 × 4,8 mm · chiude i 4 boss |
| [`stl/knob_boss.stl`](stl/knob_boss.stl) | 8 | **PETG translucido** | mozzo inferiore Ø20 × 7 mm · light guide · foro Ø8 |
| [`stl/knob_grip.stl`](stl/knob_grip.stl) | 8 | **TPU 95A** | anello superiore Ø40 × 10 mm · superficie di presa zigrinata |

La manopola del 3MF è un pezzo unico; è stata divisa sul gradino originale a **z = 10 mm** in
due solidi che condividono lo stesso piano di appoggio. In questo modo si stampano i due
materiali separatamente e si incollano dopo la pulizia del foro. Il mozzo va **sotto** (verso il
pannello), l'anello zigrinato **sopra** (parte che si tocca).

## Stampa

| Parametro | Valore |
|---|---|
| Ugello / layer | 0,4 mm / 0,20 mm |
| Perimetri | 3 |
| Riempimento | 20 % guscio e coperchio · 100 % mozzo light guide |
| Supporti | **nessuno** |
| Orientamento guscio | **retro (lato coperchio) sul piatto**: i tubi e il pozzetto crescono verso l'alto |
| Orientamento coperchio | faccia piatta sul piatto |
| Orientamento mozzo | interfaccia piatta (z = 0) sul piatto |
| Orientamento anello | faccia piatta (z = 7) sul piatto |

TPU: 20–25 mm/s, 230–240 °C, ventola quasi spenta. PETG translucido: 100 % infill per il mozzo,
altrimenti la luce si perde nelle pareti.

Stima: **~170 g** e 12–15 h (guscio ~110 g, coperchio ~35 g, 8 mozzi ~10 g, 8 anelli ~8 g).

## Minuteria

| Qtà | Pezzo |
|---|---|
| 8 | PEC11R-4215F-S0024 (24 detent, push, 6 mm D, 15 mm, M7 × 0,5) |
| 8 | WS2812B 5 mm through-hole |
| 4 | vite M3 × 10 testa piana, autofilettante |
| 8 | boccola/adattatore albero Ø8 → Ø6 mm |
| 1 | kit filo 2,0 mm per encoder |

> Il foro della manopola è **Ø8**. Il perno PEC11R è **6 mm D**: senza una boccola 8→6 la
> manopola balla. In alternativa, alesare il foro a 6 mm con una punta da 6.

## Montaggio

1. **Stampa** guscio e coperchio. Il guscio va stampato con il lato coperchio sul piatto.
2. **Manopole**: 8 mozzi in PETG translucido, 8 anelli in TPU.
3. **Encoder**: infilare gli 8 PEC11R nei tubi dal fondo, cannotto M7 attraverso il foro Ø7,2;
   dado all'interno del tubo. Il perno resta rivolto verso il pozzetto.
4. **LED**: infilare gli 8 WS2812B nei fori Ø5,6 a 16,5 mm dall'encoder, cupola verso il
   pozzetto; catena DOUT→DIN, 470 µF sul 5 V.
5. **Elettronica**: modulo ESP32-WROOM, PCF8574 e MAX3232 sul fondo, spessore massimo **9 mm**.
   Il cavo RS-232 esce da una apertura laterale verso l'adattatore DE-9 esterno.
6. **Chiusura**: 4 viti M3 × 10 nei boss angolari.
7. **Manopole**: mozzo sull'albero (foro in basso), anello sopra; **1,5 mm** tra mozzo e fondo
   del pozzetto per la corsa del pulsante.
8. **Collaudo**: T1/T2 in [docs/assembly.md](../docs/assembly.md).

## Sorgente CAD

Il file originale è [`3mf/SGI-DialBox-10mm-aperture-laterali.3mf`](3mf/SGI-DialBox-10mm-aperture-laterali.3mf).
Gli STL in `stl/` sono già in **coordinate di assieme**:

- guscio: ruotato di 180° attorno a X, da z = 2,4 a 35,4; faccia frontale a 35,4;
- coperchio: piastra 0…2,4, bordo 2,4…4,8; chiude il retro a z = 0;
- manopole: mozzo 0…7, anello 7…17; in assieme il mozzo parte da z = 18,4 e
  l'anello arriva a 35,4, a filo con la faccia frontale.

## Limiti noti

- Il guscio è profondo 33 mm ma i tubi encoder occupano i primi 23 mm: dietro restano **9,8 mm**
  utili. Una DevKitC con header **non ci sta**; serve un modulo nudo o una PCB custom.
- La variante **Mega 2560** non entra in questa scatola: usare un case esterno e portare il cavo
  attraverso l'apertura laterale.
- Il DE-9 non è avvitato al guscio: l'adattatore è esterno, collegato con un cavo diritto.
- La manopola è stata divisa in due pezzi: verificare l'incollaggio e il foro Ø8 prima di
  montare tutto.
