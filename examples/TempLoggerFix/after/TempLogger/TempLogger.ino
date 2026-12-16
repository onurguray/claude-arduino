// Temperature logger with a button to toggle logging
// Board: Arduino Uno (ATmega328P, 2 KB RAM)
//
// Wiring:
//   Button: one leg to D2, other leg to GND (uses the internal pull-up,
//           no external resistor needed; pressed = LOW).
//   TMP36:  +Vs to 5V, Vout to A0, GND to GND.
//   LED:    onboard LED on D13 shows whether logging is on.

const uint8_t BUTTON_PIN = 2;
const uint8_t LED_PIN = 13;
const uint8_t SENSOR_PIN = A0;              // TMP36

const unsigned long LOG_INTERVAL_MS = 2000; // time between log lines
const unsigned long DEBOUNCE_MS = 30;       // button must be stable this long

bool logging = false;
unsigned int pressCount = 0;

// Debounce state
bool lastRawState = HIGH;          // last raw reading (HIGH = released with pull-up)
bool stableState = HIGH;           // debounced state
unsigned long lastChangeMs = 0;

unsigned long lastLogMs = 0;

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  Serial.println(F("TempLogger ready. Press the button to start/stop logging."));
}

// Returns true once per press (on the debounced HIGH -> LOW edge).
bool buttonPressed() {
  bool raw = digitalRead(BUTTON_PIN);
  unsigned long now = millis();

  if (raw != lastRawState) {
    lastRawState = raw;
    lastChangeMs = now;            // still bouncing, restart the timer
  }

  if ((now - lastChangeMs) >= DEBOUNCE_MS && raw != stableState) {
    stableState = raw;
    if (stableState == LOW) {
      return true;
    }
  }
  return false;
}

void logTemperature() {
  int raw = analogRead(SENSOR_PIN);
  float voltage = raw * 5.0 / 1024.0;
  float tempC = (voltage - 0.5) * 100.0;

  // Print piece by piece: no String objects, no growing buffer.
  Serial.print(F("Temp: "));
  Serial.print(tempC, 2);
  Serial.print(F(" C, presses: "));
  Serial.println(pressCount);
}

void loop() {
  if (buttonPressed()) {
    pressCount++;
    logging = !logging;
    digitalWrite(LED_PIN, logging ? HIGH : LOW);
    Serial.println(logging ? F("Logging ON") : F("Logging OFF"));
    lastLogMs = millis() - LOG_INTERVAL_MS;  // log right away when turned on
  }

  if (logging && (millis() - lastLogMs >= LOG_INTERVAL_MS)) {
    lastLogMs += LOG_INTERVAL_MS;
    logTemperature();
  }
}
