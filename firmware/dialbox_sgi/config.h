/*
 * config.h — SGI Dial Box emulator
 *
 * Two boards, same firmware:
 *   ESP32-WROOM-32  : 8 encoders (KY-040 or PEC11R) + 8 buttons on PCF8574 + 8 WS2812B
 *   Arduino Mega2560: 8 encoders (KY-040 or PEC11R) + 8 buttons direct + 8 WS2812B
 *
 * The Mega version uses 5 V logic (perfect for WS2812 and MAX3232) and
 * Serial1, so RS-232 adapters are straightforward.
 */
#pragma once

#include <stdint.h>

#define FW_VERSION "1.2.0"

#define N_ENCODERS 8
#define N_BUTTONS  8
#define N_LEDS     8

struct EncoderPins {
  uint8_t a;
  uint8_t b;
};

/* ------------------------------------------------------------------ */
/*  ESP32-WROOM-32 (DevKitC v4, 38 pin)                                */
/* ------------------------------------------------------------------ */
#if defined(ARDUINO_ARCH_ESP32)

  #define BOARD_NAME "ESP32-WROOM-32"
  #define USE_PCF8574 1

  #define I2C_SDA_PIN  21
  #define I2C_SCL_PIN  22
  #define PCF8574_ADDR 0x20

  #define SGI_TX_PIN 17
  #define SGI_RX_PIN 16

  /* WS2812 data. GPIO12 is a strapping pin that must be low at boot:
   * the LED data line idles low, so it is safe. */
  #define LED_DATA_PIN 12
  #define STATUS_LED_PIN 2

  static const EncoderPins ENCODERS[N_ENCODERS] = {
    {32, 33}, {25, 26}, {27, 14}, {13, 4},
    {18, 19}, {34, 35}, {36, 39}, {23, 15},
  };

/* ------------------------------------------------------------------ */
/*  Arduino Mega 2560                                                  */
/* ------------------------------------------------------------------ */
#elif defined(ARDUINO_ARCH_AVR)

  #define BOARD_NAME "Arduino Mega 2560"
  #define USE_PCF8574 0

  /* Serial1 = TX1 18 / RX1 19, 5 V TTL to the MAX3232 */
  #define SGI_TX_PIN 18
  #define SGI_RX_PIN 19

  #define LED_DATA_PIN 30
  #define STATUS_LED_PIN 13

  /* 8 buttons on D22..D29 = PORTA bits 0..7 */
  #define BUTTON_FIRST_PIN 22

  /* 16 encoder lines on A0..A15 = PORTF then PORTK.
   * The Timer1 ISR reads PINF and PINK directly. */
  static const EncoderPins ENCODERS[N_ENCODERS] = {
    {A0, A1}, {A2, A3}, {A4, A5}, {A6, A7},
    {A8, A9}, {A10, A11}, {A12, A13}, {A14, A15},
  };

#else
  #error "Unsupported board: use ESP32 or Arduino Mega 2560"
#endif

/* ------------------------------------------------------------------ */
/*  SGI dial box protocol                                              */
/* ------------------------------------------------------------------ */
#define DIAL_REPORT_BASE  0x30
#define BTN_PRESS_BASE    0xC0
#define BTN_RELEASE_BASE  0xE0
#define SGI_BAUD          9600

static const int8_t DIAL_MAP[N_ENCODERS] = {0, 1, 2, 3, 4, 5, 6, 7};
static const int8_t DIAL_SIGN[N_ENCODERS] = {1, 1, 1, 1, 1, 1, 1, 1};

#define EDGES_PER_DETENT 4
#define POS_MIN (-32000)
#define POS_MAX ( 32000)

#define ZERO_ON_INIT  1
#define SEND_INIT_ACK 0

#define BTN_DEBOUNCE_MS 15

/* ------------------------------------------------------------------ */
/*  RGB LEDs (WS2812B, 8 px chained on one data line)                  */
/* ------------------------------------------------------------------ */
#define LED_BRIGHTNESS 96    /* global cap, 0..255 (~38 %)            */
#define LED_VAL_MIN     40   /* idle brightness inside ColorHSV()      */
#define LED_VAL_MAX    220   /* max brightness while turning           */
#define LED_FLASH_MS   250   /* white flash on button press            */

/* ------------------------------------------------------------------ */
/*  Bring-up modes (0 = normal operation)                              */
/* ------------------------------------------------------------------ */
/*  1 = encoder + button console on USB (CSV)
 *  2 = RS-232 test generator: dial 0 ramps up/down once per second
 */
#define TEST_MODE 0
