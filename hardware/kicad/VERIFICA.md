# Verifica rev A

Base del repository: `9ad6358`. KiCad 10.0.8. ERC 0 errori e 0 avvisi. DRC con controllo parità schema/PCB: 0 violazioni, 0 collegamenti mancanti, 0 differenze schema/PCB. Il report usa le regole del progetto; i courtyard dei componenti non sono stati verificati. La PCB è una proposta prototipale con connettori a cablaggio, ancora da provare nel case e al banco.

| Test eseguito | Esito |
|---|---|
| Arduino CLI, arduino:avr:mega, core 1.8.8 e Adafruit NeoPixel 1.15.5 | build OK, 9290 byte di flash, 792 byte statici RAM |
| PlatformIO, ambiente esp32dev, espressif32 9.0.0 | build OK, 979856 byte di flash, 51060 byte statici RAM |
| Monitor Python con `--selftest` | 4 report dial e 2 eventi pulsante, anche con ricezione frammentata |

Per ripetere sul progetto distribuito:

```sh
kicad-cli sch erc --exit-code-violations SGI-Carrier.kicad_sch
kicad-cli pcb drc --schematic-parity --exit-code-violations SGI-Carrier.kicad_pcb
```

Il generatore `build_board.py` ricrea il piazzamento **prima** dello sbroglio: eseguirlo solo in una directory vuota. Aprire direttamente i file KiCad consegnati per modificare la scheda sbrogliata.
