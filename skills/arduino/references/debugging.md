# Debugging reference

## Symptom → likely cause

| Symptom | Likely causes | What to check or do |
|---|---|---|
| Board resets randomly, or when a motor/servo/relay/Wi-Fi turns on | Brownout from the load sharing the supply; RAM exhaustion (AVR) | Separate supply for the load with common ground; 100–470 µF capacitor across servo/motor supply; check RAM usage |
| Works for minutes or hours, then freezes or resets (AVR) | Heap fragmentation from `String`, stack overflow | Replace `String` with `char[]` + `snprintf`; `F()` for literals; check "Global variables use" % |
| ESP32/ESP8266 reboots with "wdt reset" / "Task watchdog" | Long blocking loop or `while` wait without yielding | Make it non-blocking with `millis()`; `yield()` in long loops |
| ESP32 won't boot or upload after wiring something | Something on a strapping pin (0, 2, 5, 12, 15) | Move the part to a safe pin |
| `analogRead` always 4095 or 0 on ESP32 with Wi-Fi | ADC2 pin used while Wi-Fi is active | Move to GPIO 32–39 |
| Button presses missed or registered several times | `delay()` blocking loop; no debounce; floating input | `INPUT_PULLUP`, debounce with `millis()`, non-blocking loop |
| Input reads random values | Floating pin | Pull-up or pull-down; check the wire is actually connected |
| I2C device not found | Wrong pins for this board, wrong address, missing pull-ups, 5 V/3.3 V mismatch | Run an I2C scanner sketch; check address (OLEDs are 0x3C or 0x3D) |
| DHT returns NaN | Missing pull-up, wrong sensor type constant (DHT11 vs DHT22), reading faster than every 2 s | Fix type, add 10 kΩ pull-up, read at most every 2 s |
| Servo jitters | Weak supply, PWM conflicts, noisy ground | Separate 5–6 V supply, common ground, capacitor |
| Serial Monitor shows garbage | Baud mismatch | Match `Serial.begin()` and the monitor baud |
| Nothing printed at startup on boards with native USB | Sketch prints before USB enumerates | `while (!Serial && millis() < 3000) {}` after `Serial.begin()` |
| Variable changed in ISR never seen in `loop()` | Missing `volatile`, or multi-byte read not protected | `volatile`; copy with interrupts off (`noInterrupts()` / `interrupts()`) |
| Compile error: `'ledcSetup' was not declared` | ESP32 core 3.x API change | `ledcAttach(pin, freq, bits)` and `ledcWrite(pin, duty)` |
| Compile error: `xxx.h: No such file or directory` | Library not installed | `arduino-cli lib search`, then `lib install` |

## Debugging techniques

- **Print state changes, not every loop.** Printing every pass floods the monitor and slows timing-sensitive code.
- **Debug macro** to strip prints later:

  ```cpp
  #define DEBUG 1
  #if DEBUG
    #define DBG(x) Serial.println(x)
  #else
    #define DBG(x)
  #endif
  ```

- **Free RAM on AVR:**

  ```cpp
  int freeRam() {
    extern int __heap_start, *__brkval;
    int v;
    return (int)&v - (__brkval == 0 ? (int)&__heap_start : (int)__brkval);
  }
  ```

  On ESP32/ESP8266: `ESP.getFreeHeap()`.
- **Isolate hardware:** test each part with its library's example sketch before blaming the combined code.
- **Reset reason on ESP32:** `esp_reset_reason()` tells brownout from watchdog from panic.
