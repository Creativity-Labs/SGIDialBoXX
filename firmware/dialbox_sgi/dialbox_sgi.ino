/*
 * dialbox_sgi.ino — SGI Dial Box emulator (8 dials, 8 buttons, 8 RGB LEDs)
 * -------------------------------------------------------------------
 * Boards:
 *   ESP32-WROOM-32  : 8x KY-040 + PCF8574 buttons + WS2812B on GPIO12
 *   Arduino Mega2560: 8x KY-040 + direct buttons + WS2812B on D30,
 *                     Serial1 (D18/D19) to the MAX3232
 *
 * SGI protocol (Danaher/SGI DLS80 family):
 *   host -> box : 20 50 00 FF              (initialize)
 *   box  -> host: 0x30+d  hi  lo           (dial d, absolute int16 BE)
 *   box  -> host: 0xC0+n / 0xE0+n          (button n pressed / released)
 * -------------------------------------------------------------------
 */

#include <Arduino.h>
#include <stdarg.h>
#include <Adafruit_NeoPixel.h>
#include "config.h"

#if defined(ARDUINO_ARCH_ESP32)
  #include <Wire.h>
  #include <driver/gpio.h>
  #include <WiFi.h>
  HardwareSerial SgiSerial(2);
  #define SGI SgiSerial
#else
  #define SGI Serial1
#endif

Adafruit_NeoPixel strip(N_LEDS, LED_DATA_PIN, NEO_GRB + NEO_KHZ800);

/* ------------------------------------------------------------------ */
/*  Log helper (Serial.printf is not available on AVR)                 */
/* ------------------------------------------------------------------ */
static void logf(const char *fmt, ...) {
  char buf[96];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(buf, sizeof(buf), fmt, ap);
  va_end(ap);
  Serial.print(buf);
}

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
  uint8_t idx;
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

static bool     btnLast[N_BUTTONS];
static bool     btnStable[N_BUTTONS];
static uint32_t btnChangedAt[N_BUTTONS];

static uint32_t ledFlashUntil[N_LEDS];
static int32_t  ledLastPos[N_LEDS];

static const uint8_t INIT_SEQ[] = {0x20, 0x50};
static uint8_t initIdx = 0;

static inline void encUpdate(uint8_t i, uint8_t s) {
  int8_t d = QDEC[((enc[i].last & 0x03) << 2) | s];
  enc[i].last = s;
  enc[i].raw += d;
}

static inline uint8_t readAB(uint8_t pinA, uint8_t pinB) {
#if defined(ARDUINO_ARCH_ESP32)
  return (uint8_t)((gpio_get_level((gpio_num_t)pinA) << 1) |
                   gpio_get_level((gpio_num_t)pinB));
#else
  return (uint8_t)((digitalRead(pinA) << 1) | digitalRead(pinB));
#endif
}

#if defined(ARDUINO_ARCH_ESP32)
static void IRAM_ATTR onEncoderEdge(void *arg) {
  Encoder *e = static_cast<Encoder *>(arg);
  uint8_t s = readAB(e->pinA, e->pinB);
  encUpdate(e->idx, s);
}
#else
/* 4 kHz polling of the 16 encoder lines: PINF = A0..A7, PINK = A8..A15 */
ISR(TIMER1_COMPA_vect) {
  uint8_t pf = PINF;
  uint8_t pk = PINK;
  for (uint8_t i = 0; i < 4; ++i) {
    uint8_t v = (uint8_t)((pf >> (2 * i)) & 0x03);
    encUpdate(i, (uint8_t)(((v & 1) << 1) | (v >> 1)));
  }
  for (uint8_t i = 0; i < 4; ++i) {
    uint8_t v = (uint8_t)((pk >> (2 * i)) & 0x03);
    encUpdate(i + 4, (uint8_t)(((v & 1) << 1) | (v >> 1)));
  }
}
#endif

/* ------------------------------------------------------------------ */
/*  Buttons                                                            */
/* ------------------------------------------------------------------ */
#if USE_PCF8574
static bool pcfInit() {
  Wire.beginTransmission((uint8_t)PCF8574_ADDR);
  Wire.write((uint8_t)0xFF);
  return Wire.endTransmission() == 0;
}
#endif

static bool readButtonMask(uint8_t &mask) {
#if USE_PCF8574
  if (Wire.requestFrom((uint8_t)PCF8574_ADDR, (uint8_t)1) != 1) return false;
  int v = Wire.read();
  if (v < 0) return false;
  mask = (uint8_t)~v;
#else
  mask = (uint8_t)~PINA;          /* D22..D29, active low */
#endif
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
  SGI.write(f, sizeof(f));
}

static void sendButton(uint8_t button, bool pressed) {
  uint8_t b = (uint8_t)((pressed ? BTN_PRESS_BASE : BTN_RELEASE_BASE) + button);
  SGI.write(&b, 1);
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
    enc[i].last = readAB(enc[i].pinA, enc[i].pinB);
    interrupts();
    enc[i].lastRaw = 0;
    enc[i].frac    = 0;
    enc[i].pos     = 0;
    ledLastPos[i]  = 0;
  }
#endif

#if SEND_INIT_ACK
  SGI.write((uint8_t)0x20);
#endif

  reportAllDials();
}

static void serviceSerial() {
  while (SGI.available() > 0) {
    uint8_t b = (uint8_t)SGI.read();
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
    if (pressed) ledFlashUntil[i] = now + LED_FLASH_MS;
#if TEST_MODE == 0
    sendButton(i, pressed);
#endif
  }
}

/* ------------------------------------------------------------------ */
/*  RGB LEDs                                                           */
/* ------------------------------------------------------------------ */
static void setupLeds() {
  strip.begin();
  strip.setBrightness(LED_BRIGHTNESS);
  strip.clear();
  strip.show();

  /* boot sweep */
  for (uint8_t i = 0; i < N_LEDS; ++i) {
    strip.setPixelColor(i, strip.ColorHSV((uint16_t)i * 8192, 255, 180));
    strip.show();
    delay(45);
  }
  delay(120);
  strip.clear();
  strip.show();
}

static void updateLeds() {
  uint32_t now = millis();
  for (uint8_t i = 0; i < N_LEDS; ++i) {
    if (ledFlashUntil[i] > now) {
      strip.setPixelColor(i, strip.Color(255, 255, 255));
      continue;
    }
    int32_t p = enc[i].pos;
    int32_t d = p - ledLastPos[i];
    if (d < 0) d = -d;
    ledLastPos[i] = p;

    uint8_t hue = (uint8_t)((p * 4) & 0xFF);          /* colour follows the dial */
    int32_t val = LED_VAL_MIN + d * 24;
    if (val > LED_VAL_MAX) val = LED_VAL_MAX;
    strip.setPixelColor(i, strip.ColorHSV((uint16_t)hue * 257, 255, (uint8_t)val));
  }
  strip.show();
}

/* ------------------------------------------------------------------ */
/*  Setup                                                              */
/* ------------------------------------------------------------------ */
static void setupEncoders() {
  for (uint8_t i = 0; i < N_ENCODERS; ++i) {
    enc[i].idx = i;
    enc[i].pinA = ENCODERS[i].a;
    enc[i].pinB = ENCODERS[i].b;
    enc[i].invert = (DIAL_SIGN[i] < 0);
#if defined(ARDUINO_ARCH_ESP32)
    pinMode(enc[i].pinA, (enc[i].pinA < 34) ? INPUT_PULLUP : INPUT);
    pinMode(enc[i].pinB, (enc[i].pinB < 34) ? INPUT_PULLUP : INPUT);
#else
    pinMode(enc[i].pinA, INPUT_PULLUP);
    pinMode(enc[i].pinB, INPUT_PULLUP);
#endif
    enc[i].last = readAB(enc[i].pinA, enc[i].pinB);
  }

#if defined(ARDUINO_ARCH_ESP32)
  for (uint8_t i = 0; i < N_ENCODERS; ++i) {
    attachInterruptArg(digitalPinToInterrupt(enc[i].pinA), onEncoderEdge, &enc[i], CHANGE);
    attachInterruptArg(digitalPinToInterrupt(enc[i].pinB), onEncoderEdge, &enc[i], CHANGE);
  }
#else
  /* Timer1, CTC, 4 kHz: 16 MHz / 4000 -> OCR1A = 3999 */
  noInterrupts();
  TCCR1A = 0;
  TCCR1B = 0;
  TCNT1  = 0;
  OCR1A  = 3999;
  TCCR1B = (1 << WGM12) | (1 << CS10);
  TIMSK1 = (1 << OCIE1A);
  interrupts();
#endif
}

static void setupButtons() {
#if USE_PCF8574
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  Wire.setClock(100000);
  if (!pcfInit()) logf("[i2c] PCF8574 at 0x%02X NOT FOUND\n", PCF8574_ADDR);
#else
  for (uint8_t i = 0; i < N_BUTTONS; ++i) pinMode(BUTTON_FIRST_PIN + i, INPUT_PULLUP);
#endif

  uint8_t mask = 0;
  if (readButtonMask(mask)) {
    for (uint8_t i = 0; i < N_BUTTONS; ++i)
      btnLast[i] = btnStable[i] = ((mask >> i) & 1) != 0;
  }
}

static void setupSgi() {
#if defined(ARDUINO_ARCH_ESP32)
  SGI.begin(SGI_BAUD, SERIAL_8N1, SGI_RX_PIN, SGI_TX_PIN);
#else
  SGI.begin(SGI_BAUD);
#endif
}

void setup() {
#if defined(ARDUINO_ARCH_ESP32)
  WiFi.mode(WIFI_OFF);
#endif

  Serial.begin(115200);
  delay(100);
  logf("\nSGI dial box v%s | %s | %d dials | test %d\n",
       FW_VERSION, BOARD_NAME, N_ENCODERS, TEST_MODE);

  setupSgi();
  setupEncoders();
  setupButtons();
  setupLeds();

  pinMode(STATUS_LED_PIN, OUTPUT);
}

/* ------------------------------------------------------------------ */
/*  Loop                                                               */
/* ------------------------------------------------------------------ */
void loop() {
  static uint32_t tLed = 0, tDials = 0, tButtons = 0, tLeds = 0;

#if TEST_MODE == 1
  static uint32_t tPrint = 0;
  if (millis() - tButtons >= 5) { tButtons = millis(); updateButtons(); }
  if (millis() - tPrint >= 100) {
    tPrint = millis();
    Serial.print(millis());
    for (uint8_t i = 0; i < N_ENCODERS; ++i) {
      int32_t raw;
      noInterrupts();
      raw = enc[i].raw;
      interrupts();
      Serial.print(','); Serial.print((long)raw);
    }
    for (uint8_t i = 0; i < N_ENCODERS; ++i) {
      Serial.print(','); Serial.print((long)(enc[i].raw / EDGES_PER_DETENT));
    }
    uint8_t bm = 0;
    for (uint8_t i = 0; i < N_BUTTONS; ++i) if (btnStable[i]) bm |= (1u << i);
    Serial.print(",0x");
    if (bm < 16) Serial.print('0');
    Serial.println(bm, HEX);
  }

#elif TEST_MODE == 2
  static uint32_t tSeq = 0;
  static int16_t  v = 0;
  static int8_t   dir = 1;
  if (millis() - tSeq >= 100) {
    tSeq = millis();
    sendDial(0, v);
    Serial.print(F("[sgi] dial0=")); Serial.println(v);
    v += dir;
    if (v >= 20 || v <= 0) dir = -dir;
  }

#else
  serviceSerial();

  if (millis() - tDials >= 3)   { tDials = millis();   updateDials(); }
  if (millis() - tButtons >= 5) { tButtons = millis(); updateButtons(); }
#endif

  if (millis() - tLeds >= 33) { tLeds = millis(); updateLeds(); }

  if (millis() - tLed >= 500) {
    tLed = millis();
    digitalWrite(STATUS_LED_PIN, !digitalRead(STATUS_LED_PIN));
  }
}
