# SGI Dial Box · carrier ESP32 rev A

Aprire **SGI-Carrier.kicad_pro** con KiCad 10. Lo schema, il circuito stampato a due strati, le librerie locali e la distinta della carrier sono in questa cartella. Stadio prototipale. Il DevKitC ESP32-WROOM-32, gli otto encoder PEC11R, gli otto pixel e il DE-9 sono **esterni**, collegati tramite cavetti. Il firmware supporta anche Mega 2560; la carrier qui disegnata è per il cablaggio ESP32 a 3,3 V.

## Connettori (pin 1 = piazzola quadrata)

| Connettore | Segnali in ordine dal pin 1 |
|---|---|
| J1 … J8 | A, B, pulsante, GND. Unire il comune dell'encoder e un contatto del pulsante a GND. J1 è il dial 0. |
| J9 → ESP32 | GPIO32, 33, 25, 26, 27, 14, 13, 4 |
| J10 → ESP32 | GPIO18, 19, 34, 35, 36, 39, 23, 15 |
| J11 → ESP32 | GND, **3V3 dal DevKitC**, GPIO21/SDA, GPIO22/SCL, GPIO17/TX, GPIO16/RX, GPIO12/LED |
| J12 ingresso | +5 V regolati, GND. Alimenta la catena pixel e il buffer AHCT. Il DevKitC ha la sua alimentazione USB. Massa comune tramite J11. |
| J13 → pixel 0 | +5 V, DIN, GND. Sul pannello distribuire alimentazione e massa agli otto pixel, DOUT di ciascuno al DIN del successivo. Usare pixel con bypass locale da 100 nF, o aggiungerlo presso ciascun LED. |
| J14 → cablaggio SGI | TX dal box, RX verso il box, CTS asserito, DCD asserito, GND. Nel cablaggio storico del repository vanno rispettivamente ai pin **3, 2, 5, 8, 7**. Verificare la specifica della workstation: non tutte le SGI hanno la stessa presa o lo stesso pinout. |

U1 è il PCF8574P DIP16 con A0/A1/A2 a massa (0x20, non la variante A). RN1–RN3 sono reti a otto resistori **con comune al pin 1**, 10 kΩ, SIP9 passo 2,54 mm. C1–C16 sono posizioni per filtro A/B opzionale: iniziare non popolati e verificare conteggi ai giri più rapidi prima di aggiungere capacità. La carrier include pull-up esterni anche per GPIO34–39. R7 mantiene GPIO12 basso al reset. Alimentare i due domini prima delle prove di segnale.

U2 è MAX3232CPE+ DIP16 a 3,3 V. C17–C21 da 100 nF sono ceramici (almeno 16 V). U3 è SN74AHCT125N DIP14 a 5 V: abilita il primo canale, tiene definiti gli ingressi inutilizzati e pilota il primo DIN tramite 330 Ω. Per i condensatori radiali il pin 1 è positivo. Header diritti passo 2,54 mm; passivi SMD 0805, C24 radiale passo 5 mm, C25 passo 2 mm. Per il prototipo scegliere capacità radiali compatibili anche in diametro e altezza.

## Meccanica e collaudo

Carrier **78 × 85 mm**, spessore nominale 1,6 mm. I centri dei quattro fori Ø3,2 mm sono (3,5; 3,5), (74,5; 3,5), (3,5; 81) e (74,5; 81) mm dall'origine del PCB. Verificare la sagoma a scala 1:1, la quota sotto i mozzi e il percorso dei cavi con i pezzi reali. Il tappo stampato non ha colonnine dedicate a questi fori.

1. A scheda spenta verificare continuità GND e isolamento fra 5 V e 3V3. Controllare orientamento dei DIP, pin comune delle reti e polarità degli elettrolitici.
2. Alimentare al banco con limitazione di corrente, senza SGI; verificare U1/U2 a 3,3 V e U3 a 5 V. Verificare indirizzo I²C 0x20, otto pulsanti e direzione degli otto encoder in TEST_MODE 1.
3. Collegare un pixel, poi tutti e otto. Verificare ordine, assorbimento e leggibilità attraverso un campione di PETG. J13 DIN non deve mai raggiungere un GPIO ESP32 a 5 V.
4. Misurare il positivo su CTS e DCD riferito a GND. Con il collaudatore PC in modalità senza handshake usare il cablaggio a tre fili specificato in **docs/assembly.md**. Verificare byte e init con analizzatore/monitor; solo dopo passare alla workstation.

## Riscontro del firmware

La build include uno sketch Arduino comune e due ambienti PlatformIO. Mega campiona A0…A15 con Timer1 e legge i pulsanti su D22…D29; ESP32 usa interrupt sui sedici segnali A/B e il PCF via I²C. Entrambi emettono posizioni a 9600 8N1 e pilotano otto NeoPixel. Il decoder host passa il self-test. Il firmware riconosce già il prefisso **20 50**, mentre lo strumento host trasmette **20 50 00 FF**: l'ACK è disabilitato di default. La compatibilità completa con il driver SGI richiede una cattura al banco.

Fonti: [MAX3232](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX3222-MAX3241.pdf), [PCF8574](https://www.ti.com/lit/ds/symlink/pcf8574.pdf), [AHCT125](https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf), [ESP32 DevKitC](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html), [SGI: varianti di cablaggio seriale](https://tech-pubs.net/sgi_hw_enduser/books/Origin200_OG/sgi_html/apb.html).
