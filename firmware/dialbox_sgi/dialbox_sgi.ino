/*
 * dialbox_sgi.ino
 * -------------------------------------------------------------------
 * SGI Dial Box emulator: 8x KY-040 rotary encoders (8 dials) plus the
 * 8 integrated push buttons, presented to a Silicon Graphics
 * workstation as the classic "dials" peripheral on a 9600 8N1 line.
 *
 * The 8 buttons are read through a PCF8574 I2C expander, because 8
 * encoders already use 16 GPIOs.
 *
 * Wire protocol (Danaher/SGI DLS80 family):
 *
 *   host -> box : 20 50 00 FF              (initialize)
 *   box  -> host: 0x30+d  hi  lo           (dial d, absolute position,
 *                                           signed 16 bit big-endian)
 *   box  -> host: 0xC0+n                   (button n pressed)
 *   box  -> host: 0xE0+n                   (button n released)
 *
 * Hardware: ESP32 DevKitC (WROOM-32), PCF8574 at 0x20, MAX3232 (3.3 V)
 * as DCE on a female DE-9, straight cable to the SGI EIA-232 port.
 * -------------------------------------------------------------------
 */

#include <Arduino.h>
#include <Wire.h>
#include <driver/gpio.h>
#include "config.h"

#if TEST_MODE == 0
#include <WiFi.h>
#endif

HardwareSerial SgiSerial(SGI_UART_NUM);

/* ------------------------------------------------------------------ */
/*  Quadrature decoder                                                 */
/* ------------------------------------------------------------------ */
static const int8_t QDEC[16] = {
   0, -1,  1,  0,
   1,  0,  0, -1,
  -1,  0,  0,  1,
   0,  1, -1,  0
};

struct Encoder {
  uint8_t pinA;
  uint8_t pinB;
  bool    invert;
  volatile int32_t raw;
  volatile uint8_t last;
  int32_t lastRaw;
  int32_t frac;
  int32_t pos;
};

static Encoder enc[N_ENCODERS];

/* buttons: one bit per button, 1 = pressed */
static bool     btnLast[N_BUTTONS];
static bool     btnStable[N_BUTTONS];
static uint32_t btnChangedAt[N_BUTTONS];

static const uint8_t INIT_SEQ[] = {0x20, 0x50};
static uint8_t initIdx = 0;

static inline bool pinHasPullup(uint8_t p) { return p < 34 || p > 39; }

static inline uint8_t readAB(const Encoder &e) {
  return (uint8_t)((gpio_get_level((gpio_num_t)e.pinA) << 1) |
                   gpio_get_level((gpio_num_t)e.pinB));
}

static void IRAM_ATTR onEncoderEdge(void *arg) {
  Encoder *e = static_cast<Encoder *>(arg);
  uint8_t s = (uint8_t)((gpio_get_level((gpio_num_t)e->pinA) << 1) |
                        gpio_get_level((gpio_num_t)e->pinB));
  int8_t d = QDEC[((e->last & 0x03) << 2) | s];
  e->last = s;
  e->raw += d;
}

/* ------------------------------------------------------------------ */
/*  PCF8574 buttons                                                    */
/* ------------------------------------------------------------------ */
static bool pcfInit() {
  Wire.beginTransmission((uint8_t)PCF8574_ADDR);
  Wire.write((uint8_t)0xFF);            /* all pins high = inputs */
  return Wire.endTransmission() == 0;
}

static bool readButtonMask(uint8_t &mask) {
  if (Wire.requestFrom((uint8_t)PCF8574_ADDR, (uint8_t)1) != 1) return false;
  int v = Wire.read();
  if (v < 0) return false;
  mask = (uint8_t)~v;                   /* active low -> 1 = pressed */
  return true;
}

/* ------------------------------------------------------------------ */
/*  SGI transmit helpers                                               */
/* ------------------------------------------------------------------ */
static void sendDial(uint8_t dial, int16_t value) {
  uint8_t f[3];
  f[0] = (uint8_t)(DIAL_REPORT_BASE + dial);
  f[1] = (uint8_t)((uint16_t)value >> 8);
  f[2] = (uint8_t)((uint16_t)value & 0xFF);
  SgiSerial.write(f, sizeof(f));
}

static void sendButton(uint8_t button, bool pressed) {
  uint8_t b = (uint8_t)((pressed ? BTN_PRESS_BASE : BTN_RELEASE_BASE) + button);
  SgiSerial.write(&b, 1);
}

static void reportAllDials() {
  for (uint8_t i = 0; i < N_ENCODERS; ++i) {
    int8_t dial = DIAL_MAP[i];
    if (dial >= 0) sendDial((uint8_t)dial, (int16_t)enc[i].pos);
  }
}

/* ------------------------------------------------------------------ */
/*  Host initialisation                                                */
/* ------------------------------------------------------------------ */
static void handleInit() {
  Serial.println(F("[sgi] init sequence 20 50 ..."));

#if ZERO_ON_INIT
  for (uint8_t i = 0; i < N_ENCODERS; ++i) {
    noInterrupts();
    enc[i].raw  = 0;
    enc[i].last = readAB(enc[i]);
    interrupts();
    enc[i].lastRaw = 0;
    enc[i].frac    = 0;
    enc[i].pos     = 0;
  }
#endif

#if SEND_INIT_ACK
  SgiSerial.write((uint8_t)0x20);
#endif

  reportAllDials();
}

static void serviceSerial() {
  while (SgiSerial.available() > 0) {
    uint8_t b = (uint8_t)SgiSerial.read();
    if (b == INIT_SEQ[initIdx]) {
      if (++initIdx == sizeof(INIT_SEQ)) {
        initIdx = 0;
        handleInit();
      }
    } else {
      initIdx = (b == INIT_SEQ[0]) ? 1 : 0;
    }
  }
}

/* ------------------------------------------------------------------ */
/*  Periodic work                                                      */
/* ------------------------------------------------------------------ */
static void updateDials() {
  for (uint8_t i = 0; i < N_ENCODERS; ++i) {
    int32_t raw;
    noInterrupts();
    raw = enc[i].raw;
    interrupts();

    int32_t delta = raw - enc[i].lastRaw;
    if (delta == 0) continue;
    enc[i].lastRaw = raw;

    int32_t total = enc[i].frac + delta;
    int32_t steps = total / EDGES_PER_DETENT;
    enc[i].frac   = total - steps * EDGES_PER_DETENT;
    if (steps == 0) continue;

    int32_t next = enc[i].pos + (enc[i].invert ? -steps : steps);
    if (next < POS_MIN) next = POS_MIN;
    if (next > POS_MAX) next = POS_MAX;
    if (next == enc[i].pos) continue;

    enc[i].pos = next;
    int8_t dial = DIAL_MAP[i];
    if (dial >= 0) sendDial((uint8_t)dial, (int16_t)next);
  }
}

static void updateButtons() {
  uint8_t mask;
  if (!readButtonMask(mask)) return;

  uint32_t now = millis();
  for (uint8_t i = 0; i < N_BUTTONS; ++i) {
    bool pressed = ((mask >> i) & 1) != 0;

    if (pressed != btnLast[i]) {
      btnLast[i]      = pressed;
      btnChangedAt[i] = now;
      continue;
    }
    if (pressed == btnStable[i]) continue;
    if (now - btnChangedAt[i] < BTN_DEBOUNCE_MS) continue;

    btnStable[i] = pressed;
#if TEST_MODE == 0
    sendButton(i, pressed);
#endif
  }
}

/* ------------------------------------------------------------------ */
/*  Setup / loop                                                       */
/* ------------------------------------------------------------------ */
void setup() {
#if TEST_MODE == 0
  WiFi.mode(WIFI_OFF);
#endif

  Serial.begin(115200);
  delay(50);
  Serial.printf("\n[%s] SGI dial box v%s · %d dials · test mode %d\n",
                __FILE__, FW_VERSION, N_ENCODERS, TEST_MODE);

  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  Wire.setClock(100000);
  bool pcf = pcfInit();
  Serial.printf("[i2c] PCF8574 at 0x%02X: %s\n", PCF8574_ADDR,
                pcf ? "ok" : "NOT FOUND");

  for (uint8_t i = 0; i < N_ENCODERS; ++i) {
    const EncoderPins &p = ENCODERS[i];
    enc[i].pinA   = p.a;
    enc[i].pinB   = p.b;
    enc[i].invert = (DIAL_SIGN[i] < 0);

    pinMode(p.a, pinHasPullup(p.a) ? INPUT_PULLUP : INPUT);
    pinMode(p.b, pinHasPullup(p.b) ? INPUT_PULLUP : INPUT);

    enc[i].last = readAB(enc[i]);
    attachInterruptArg(digitalPinToInterrupt(p.a), onEncoderEdge, &enc[i], CHANGE);
    attachInterruptArg(digitalPinToInterrupt(p.b), onEncoderEdge, &enc[i], CHANGE);
  }

  uint8_t mask = 0;
  if (readButtonMask(mask)) {
    for (uint8_t i = 0; i < N_BUTTONS; ++i) {
      btnLast[i] = btnStable[i] = ((mask >> i) & 1) != 0;
    }
  }

  pinMode(STATUS_LED_PIN, OUTPUT);

#if TEST_MODE != 1
  SgiSerial.begin(SGI_BAUD, SERIAL_8N1, SGI_RX_PIN, SGI_TX_PIN);
#endif
}

void loop() {
  static uint32_t tLed = 0;

#if TEST_MODE == 1
  /* Encoder + button console: raw edges, detents, button mask. */
  static uint32_t tPrint = 0, tBtn = 0;
  if (millis() - tBtn >= 5) { tBtn = millis(); updateButtons(); }

  if (millis() - tPrint >= 100) {
    tPrint = millis();
    Serial.print(millis());
    for (uint8_t i = 0; i < N_ENCODERS; ++i) {
      int32_t raw;
      noInterrupts();
      raw = enc[i].raw;
      interrupts();
      Serial.printf(",%ld", (long)raw);
    }
    for (uint8_t i = 0; i < N_ENCODERS; ++i) {
      Serial.printf(",%ld", (long)(enc[i].raw / EDGES_PER_DETENT));
    }
    uint8_t bm = 0;
    for (uint8_t i = 0; i < N_BUTTONS; ++i) if (btnStable[i]) bm |= (1u << i);
    Serial.printf(",0x%02X\n", bm);
  }

#elif TEST_MODE == 2
  /* RS-232 generator: dial 0 ramps 0..20 and back, one step per 100 ms. */
  static uint32_t tSeq = 0;
  static int16_t  v = 0;
  static int8_t   dir = 1;
  if (millis() - tSeq >= 100) {
    tSeq = millis();
    sendDial(0, v);
    Serial.printf("[sgi] dial0=%d\n", v);
    v += dir;
    if (v >= 20 || v <= 0) dir = -dir;
  }

#else
  static uint32_t tDials = 0, tButtons = 0;

  serviceSerial();

  if (millis() - tDials >= 3) {
    tDials = millis();
    updateDials();
  }
  if (millis() - tButtons >= 5) {
    tButtons = millis();
    updateButtons();
  }
#endif

  if (millis() - tLed >= 500) {
    tLed = millis();
    digitalWrite(STATUS_LED_PIN, !digitalRead(STATUS_LED_PIN));
  }
}
