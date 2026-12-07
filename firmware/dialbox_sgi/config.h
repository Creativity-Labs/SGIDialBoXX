/*
 * config.h — SGI Dial Box emulator (6x KY-040)
 *
 * Target: ESP32 DevKitC v4, ESP32-WROOM-32 (38 pin).
 * Do NOT use a WROVER module: GPIO16/17 are the PSRAM pins there.
 */
#pragma once

#include <stdint.h>

#define FW_VERSION "1.0.0"

/* ------------------------------------------------------------------ */
/*  Pin map                                                            */
/* ------------------------------------------------------------------ */
/*  Encoder i: A = CLK, B = DT, SW = integrated push button.
 *  All KY-040 modules run at 3.3 V: their onboard 10k pull-ups then
 *  produce 3.3 V logic, safe for the ESP32.
 *  GPIO34..39 are input-only and have no internal pull-up: they rely
 *  on the module pull-ups (fit external 10k on the PCB as backup).
 */
struct EncoderPins {
  uint8_t a;
  uint8_t b;
  uint8_t sw;
};

static const EncoderPins ENCODERS[6] = {
  {32, 33, 21},  /* ENC1 */
  {25, 26, 22},  /* ENC2 */
  {27, 14, 23},  /* ENC3 */
  {13,  4, 36},  /* ENC4 */
  {18, 19, 39},  /* ENC5 */
  {34, 35, 15},  /* ENC6 */
};

/* RS-232 side: UART2, keeps UART0 (GPIO1/3) free for USB debug/flash. */
#define SGI_UART_NUM 2
#define SGI_TX_PIN   17
#define SGI_RX_PIN   16

#define STATUS_LED_PIN 2   /* onboard LED of the DevKitC */

/* ------------------------------------------------------------------ */
/*  SGI dial box protocol                                              */
/* ------------------------------------------------------------------ */
#define DIAL_REPORT_BASE  0x30  /* 0x30 + dial index, then 2 bytes BE  */
#define BTN_PRESS_BASE    0xC0  /* 0xC0 + button index                  */
#define BTN_RELEASE_BASE  0xE0  /* 0xE0 + button index                  */
#define SGI_BAUD          9600

/* Physical encoder -> SGI dial number (0..7). -1 = not reported. */
static const int8_t DIAL_MAP[6] = {0, 1, 2, 3, 4, 5};

/* +1 / -1: per-dial direction. Flip if a knob feels reversed. */
static const int8_t DIAL_SIGN[6] = {1, 1, 1, 1, 1, 1};

/* KY-040: 20 detents/rev, 4 quadrature edges per detent.
 * One report is emitted every EDGES_PER_DETENT edges, so the SGI host
 * sees exactly one count per detent. Set to 1 for 4x resolution. */
#define EDGES_PER_DETENT 4

/* Absolute position sent to the host (signed 16 bit). Clamped to avoid
 * a wrap-around jump: the driver computes delta = new - old without
 * handling 16-bit wrap. +/-32000 detents is far beyond any real use. */
#define POS_MIN (-32000)
#define POS_MAX ( 32000)

/* After the 20 50 00 FF init sequence:
 *  - ZERO_ON_INIT: reset counters so device and host baselines agree.
 *  - SEND_INIT_ACK: send a 0x20 status byte (some drivers expect it;
 *    off by default because it would break 3-byte framing if not).
 */
#define ZERO_ON_INIT  1
#define SEND_INIT_ACK 0

#define BTN_DEBOUNCE_MS 15

/* ------------------------------------------------------------------ */
/*  Bring-up modes (0 = normal operation)                              */
/* ------------------------------------------------------------------ */
/*  1 = encoder console on USB: raw edges + detent position as CSV
 *  2 = RS-232 test generator: dial 0 ramps up/down once per second
 */
#define TEST_MODE 0
