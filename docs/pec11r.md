# Variante encoder PEC11R

Sostituisce gli 8 moduli KY-040 con encoder **Bourns PEC11R-4215F-S0024**: incrementali,
24 detent, **pulsante momentaneo** integrato, albero 6 mm D da 15 mm, boccola filettata
**M7 × 0,5** con dado in dotazione.

È l’encoder del build attuale: click vero e qualità meccanica. Il KY-040 è un
modulo clone con pulsante spesso duro o che si blocca; il PEC11R ha corsa 0,5 mm e forza
~6 N, con 30.000 cicli di rotazione e 20.000 click.

## Cosa cambia rispetto alla BOM base

| Qtà | Pezzo |
|---|---|
| 8 | **PEC11R-4215F-S0024** |
| 24 | Resistenza **10 kΩ** (2 per A/B + 1 per SW2, per encoder) |
| 16 | Condensatore **100 nF** su A/B verso GND |
| 1 | Filo 24–26 AWG o basetta passo **2,0 mm** |

Il resto (ESP32/Mega, MAX3232, PCF8574, 8 WS2812B, alimentazione) resta identico.
BOM: [`hardware/BOM.csv`](../hardware/BOM.csv) (PEC11R is the current build).
Schema: [`hardware/schematic_pec11r.svg`](../hardware/schematic_pec11r.svg).

> I pin del PEC11R sono passo **2,0 mm**: non entrano in un header 2,54. Saldare fili
> direttamente o usare una basetta dedicata.

## Pinout e collegamento

Il PEC11R è **passivo**: non ha VCC. I cinque pin sono:

| Pin | Collegamento |
|---|---|
| A | GPIO encoder A + **10 kΩ a 3V3** (5 V sul Mega) + **100 nF a GND** |
| C (comune) | **GND** |
| B | GPIO encoder B + **10 kΩ a 3V3** (5 V sul Mega) + **100 nF a GND** |
| SW1 | **GND** |
| SW2 | Ingresso pulsante (PCF P0…P7 sull'ESP32, D22…D29 sul Mega) + **10 kΩ a 3V3/5V** |

La mappa GPIO degli encoder è la stessa del progetto:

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

Sul Mega i pulsanti sono diretti su D22…D29 e i pull-up vanno a 5 V.

## Firmware

Nessuna modifica:

- 24 impulsi/giro = 96 fronti = **4 fronti per detent**, quindi `EDGES_PER_DETENT 4` dà
  **1 conteggio per click** (24 conteggi/giro).
- Il pulsante è un contatto verso GND, attivo basso, con debounce 15 ms.
- `DIAL_MAP` e `DIAL_SIGN` restano quelli attuali.

## Meccanica

- Foro del tubo **Ø7,2 mm** per la boccola M7 × 0,5; dado dal lato interno del tubo.
- L'encoder entra **dal lato coperchio** nel tubo Ø22: corpo dentro il tubo, cannotto attraverso
  il fondo, perno rivolto verso il pozzetto.
- La manopola ha foro **Ø8 mm** (non 6,1): sul perno D da 6 mm serve una **boccola 8→6** oppure
  un'alesatura a 6 mm. Non è previsto un grano: il fissaggio è a pressione/incollaggio.
- Lascia **1,5 mm** tra il mozzo della manopola e il fondo del pozzetto. Premendo, il perno
  scende di 0,5 mm e il click arriva.
- Il LED sta a **16,5 mm** dal centro dell'encoder, nel foro Ø5,6 del fondo del pozzetto:
  illumina il mozzo PETG translucido dal basso.

## Collaudo

1. Senza manopola, premi il perno nudo con un cacciavite: deve scattare e tornare.
2. Monta la manopola a 1,5 mm dal lid, serra il grano, premi: il click deve arrivare.
3. Se il click non arriva, alza la manopola di 0,5 mm; se è duro, controlla che il grano non
   stia mordendo il cannotto invece del perno.

## Acquisto

- Mouser: **652-PEC11R-4215F-S24**
- DigiKey: **PEC11R-4215F-S0024-ND**
- [Datasheet](https://www.bourns.com/docs/Product-Datasheets/PEC11R.pdf)
- Prezzo indicativo: 2,5–3,5 € l'uno.
