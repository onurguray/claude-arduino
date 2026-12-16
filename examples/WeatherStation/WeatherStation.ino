// WeatherStation: ESP32 DevKit + DHT22 + 0.96" SSD1306 I2C OLED.
// Reads temperature and humidity every 2 s and shows them on the OLED and on Serial (115200).
//
// Hardware assumptions (change the constants below if yours differ):
//   - Classic ESP32 DevKit (ESP32-WROOM), 3.3 V logic.
//   - DHT22 DATA on GPIO 4, with a 10 k pull-up to 3V3 (most 3-pin DHT22 modules already have one).
//   - SSD1306 128x64 on the default I2C pins (SDA 21, SCL 22) at address 0x3C.
//
// Libraries (Library Manager): "DHT sensor library" + "Adafruit Unified Sensor",
// "Adafruit SSD1306" + "Adafruit GFX Library".

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <DHT.h>

// ---- Pins and settings ----
const uint8_t DHT_PIN = 4;          // Safe GPIO: not a strapping pin, not input-only
const uint8_t DHT_TYPE = DHT22;
const uint8_t I2C_SDA_PIN = 21;     // ESP32 default I2C pins
const uint8_t I2C_SCL_PIN = 22;
const uint8_t OLED_ADDRESS = 0x3C;  // Some modules use 0x3D (check the jumper/label on the back)
const uint8_t SCREEN_WIDTH = 128;
const uint8_t SCREEN_HEIGHT = 64;   // Use 32 for the 128x32 variant
const int8_t OLED_RESET_PIN = -1;   // Most 4-pin modules have no reset pin

const unsigned long READ_INTERVAL_MS = 2000;  // DHT22 can't be read faster than every 2 s
const bool USE_FAHRENHEIT = false;

DHT dht(DHT_PIN, DHT_TYPE);
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET_PIN);

bool displayOk = false;
unsigned long lastReadMs = 0;
uint8_t failedReads = 0;

void showMessage(const char *line1, const char *line2) {
  if (!displayOk) return;
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(line1);
  display.println(line2);
  display.display();
}

void showReading(float temperature, float humidity) {
  if (!displayOk) return;
  char buf[16];

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);
  display.setCursor(0, 0);
  display.print(F("Weather station"));

  display.setTextSize(2);
  display.setCursor(0, 18);
  snprintf(buf, sizeof(buf), "%.1f %c", temperature, USE_FAHRENHEIT ? 'F' : 'C');
  display.print(buf);

  display.setCursor(0, 42);
  snprintf(buf, sizeof(buf), "%.1f %%", humidity);
  display.print(buf);

  display.display();
}

void readAndReport() {
  float humidity = dht.readHumidity();
  float temperature = dht.readTemperature(USE_FAHRENHEIT);

  if (isnan(humidity) || isnan(temperature)) {
    failedReads++;
    Serial.printf("DHT22 read failed (%u in a row). Check wiring, pull-up and DHT_PIN.\n", failedReads);
    // Keep the last good value on screen for a few misses; DHT22 occasionally drops a read.
    if (failedReads >= 3) showMessage("Sensor error", "Check DHT22 wiring");
    return;
  }

  failedReads = 0;
  Serial.printf("Temp: %.1f %c  Humidity: %.1f %%\n",
                temperature, USE_FAHRENHEIT ? 'F' : 'C', humidity);
  showReading(temperature, humidity);
}

void setup() {
  Serial.begin(115200);
  delay(200);  // Give the USB serial a moment so the first lines aren't lost
  Serial.println();
  Serial.println("WeatherStation starting (ESP32 + DHT22 + SSD1306)");

  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  displayOk = display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS);
  if (!displayOk) {
    // Keep running so readings still appear on Serial.
    Serial.printf("SSD1306 not found at 0x%02X. Check SDA/SCL wiring or try 0x3D.\n", OLED_ADDRESS);
  }
  showMessage("Weather station", "Waiting for sensor...");

  dht.begin();
  // First read happens after READ_INTERVAL_MS, which also covers the DHT22's power-up settle time.
  lastReadMs = millis();
}

void loop() {
  unsigned long now = millis();
  if (now - lastReadMs >= READ_INTERVAL_MS) {
    lastReadMs = now;
    readAndReport();
  }
  // Room for more non-blocking tasks here (button, Wi-Fi, ...).
}
