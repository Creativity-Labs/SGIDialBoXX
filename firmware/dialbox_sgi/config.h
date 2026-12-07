/*
 * config.h — SGI Dial Box emulator (8x KY-040, buttons on PCF8574)
 *
 * Target: ESP32 DevKitC v4, ESP32-WROOM-32 (38 pin).
 * Do NOT use a WROVER module: GPIO16/17 are the PSRAM pins there.
 */
#pragma once

#include <stdint.h>

#define FW_VERSION "1.1.0"

/* ------------------------------------------------------------------ */
/*  Pin map                                                            */
/* ------------------------------------------------------------------ */
/*  8 encoders: A = CLK, B = DT. The 8 push buttons are read through a
 *  PCF8574 I2C expander (0x20) to keep the ESP32 pin count sane.
 *  All KY-040 modules run at 3.3 V.
 */
struct EncoderPins {
  uint8_t a;
  uint8_t b;
};

static const EncoderPins ENCODERS[8] = {
  {32, 33},  /* ENC1 */
  {25, 26},  /* ENC2 */
  {27, 14},  /* ENC3 */
  {13,  4},  /* ENC4 */
  {18, 19},  /* ENC5 */
  {34, 35},  /* ENC6 */
  {36, 39},  /* ENC7 */
  {23, 15},  /* ENC8 */
};

#define SGI_UART_NUM 2
#define SGI_TX_PIN   17
#define SGI_RX_PIN   16

#define I2C_SDA_PIN  21
#define I2C_SCL_PIN  22
#define PCF8574_ADDR 0x20

#define STATUS_LED_PIN 2

#define N_ENCODERS 8
#define N_BUTTONS  8

/* ------------------------------------------------------------------ */
/*  SGI dial box protocol                                              */
/* ------------------------------------------------------------------ */
#define DIAL_REPORT_BASE  0x30
#define BTN_PRESS_BASE    0xC0
#define BTN_RELEASE_BASE  0xE0
#define SGI_BAUD          9600

/* Physical encoder -> SGI dial number (0..7). -1 = not reported. */
static const int8_t DIAL_MAP[8] = {0, 1, 2, 3, 4, 5, 6, 7};

/* +1 / -1: per-dial direction. */
static const int8_t DIAL_SIGN[8] = {1, 1, 1, 1, 1, 1, 1, 1};

/* KY-040: 20 detents/rev, 4 quadrature edges per detent. */
#define EDGES_PER_DETENT 4

/* Absolute position, clamped to avoid a 16-bit wrap jump. */
#define POS_MIN (-32000)
#define POS_MAX ( 32000)

#define ZERO_ON_INIT  1
#define SEND_INIT_ACK 0

#define BTN_DEBOUNCE_MS 15

/* ------------------------------------------------------------------ */
/*  Bring-up modes (0 = normal operation)                              */
/* ------------------------------------------------------------------ */
/*  1 = encoder + button console on USB (CSV)
 *  2 = RS-232 test generator: dial 0 ramps up/down once per second
 */
#define TEST_MODE 0
