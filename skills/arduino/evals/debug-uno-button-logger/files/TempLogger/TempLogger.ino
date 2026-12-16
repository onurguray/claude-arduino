// Temperature logger with a button to toggle logging
// Board: Arduino Uno

const int buttonPin = 2;
const int ledPin = 13;
const int sensorPin = A0;   // TMP36

bool logging = false;
int pressCount = 0;
String logBuffer = "";

void onPress() {
  pressCount++;
}

void setup() {
  Serial.begin(9600);
  pinMode(buttonPin, INPUT);
  pinMode(ledPin, OUTPUT);
  attachInterrupt(digitalPinToInterrupt(buttonPin), onPress, RISING);
}

void loop() {
  if (digitalRead(buttonPin) == HIGH) {
    logging = !logging;
    digitalWrite(ledPin, logging);
  }

  if (logging) {
    int raw = analogRead(sensorPin);
    float voltage = raw * 5.0 / 1024.0;
    float tempC = (voltage - 0.5) * 100.0;
    logBuffer = logBuffer + "Temp: " + String(tempC) + " C, presses: " + String(pressCount) + "\n";
    Serial.print(logBuffer);
  }

  delay(2000);
}
