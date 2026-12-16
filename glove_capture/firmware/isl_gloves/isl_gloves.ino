// ISL Glove Firmware v3 (adaptive range): 2 gloves x 5 flex sensors -> JSON over USB serial
// Output (50 Hz):  {"left":[t,i,m,r,p],"right":[t,i,m,r,p]}   each value 0.0 (open) .. 1.0 (bent)
// Matches glove_capture/live_demo/fusion_server5.py (and fusion_server4.py), 115200 baud.
//
// HOW RANGES WORK (no fixed table, nothing saved):
//   Every finger keeps its own running min/max of what it has read. The range grows instantly
//   when a new extreme is seen and shrinks very slowly, so it follows the glove if fit/wiring drifts.
//   After putting the gloves on: press BOOT (or send 'c'), then slowly open and close both hands
//   fully 3-4 times for 8 s while the LED blinks. That teaches every finger its current range.
//
// Serial commands: 'c' = learn ranges (8 s), 'r' = reset ranges, 'p' = print ranges, 'v' = raw ADC view.
//
// NOTE: Left pins (25,26,27,14,13) are ADC2: they do NOT work while WiFi/Bluetooth is on. USB serial only.

const int LEFT_PINS[5]  = {25, 26, 27, 14, 13};   // thumb, index, middle, ring, pinky
const int RIGHT_PINS[5] = {36, 34, 35, 32, 33};   // thumb, index, middle, ring, pinky

const int BTN_PIN = 0;    // BOOT button
const int LED_PIN = 2;    // onboard LED

const int   OVERSAMPLE   = 8;
const float SMOOTHING    = 0.35f;     // 0..1, higher = more responsive
const unsigned long PERIOD_MS = 20;   // 50 Hz
const unsigned long LEARN_MS  = 8000;

const int   DEAD_RAW     = 120;       // reading below this = open circuit / lost contact
const int   MIN_SPAN     = 100;       // finger must have moved this many counts before it is trusted
const int   SHRINK_ABOVE = 300;       // only shrink the range while it is wider than this
const float SHRINK_RATE  = 0.0002f;   // per sample (~3 min time constant at 50 Hz)

// Voltage DROPS when bent (flex sensor on 3.3V side, resistor to GND).
const bool BENT_IS_HIGHER = false;

// What a dead (~0) reading means for each finger:
//   true  = sensor loses contact when the finger is straight -> treat as OPEN
//   false = sensor loses contact when the finger is bent     -> treat as BENT
//            LT     LI     LM     LR     LP     RT     RI     RM     RR     RP
const bool DEAD_IS_OPEN[10] = {false, false, true,  true,  true,  false, false, false, true,  false};

float smoothed[10];
float lo[10], hi[10];
bool  rawMode = false;

int pinFor(int i) { return (i < 5) ? LEFT_PINS[i] : RIGHT_PINS[i - 5]; }

int readPin(int pin) {
  long sum = 0;
  for (int k = 0; k < OVERSAMPLE; k++) sum += analogRead(pin);
  return (int)(sum / OVERSAMPLE);
}

void updateSmoothed() {
  for (int i = 0; i < 10; i++) smoothed[i] += SMOOTHING * (readPin(pinFor(i)) - smoothed[i]);
}

void resetRanges() {
  for (int i = 0; i < 10; i++) { lo[i] = 4095; hi[i] = 0; }
}

void updateRange(int i) {
  float v = smoothed[i];
  if (v < DEAD_RAW) return;                 // never learn from dropouts
  if (v < lo[i]) lo[i] = v;
  if (v > hi[i]) hi[i] = v;
  if (hi[i] - lo[i] > SHRINK_ABOVE) {       // slow forgetting so the range can follow drift
    lo[i] += SHRINK_RATE * (v - lo[i]);
    hi[i] += SHRINK_RATE * (v - hi[i]);
  }
}

void printRanges() {
  for (int i = 0; i < 10; i++) {
    int span = (hi[i] > lo[i]) ? (int)(hi[i] - lo[i]) : 0;
    Serial.printf("# %s finger %d: %d .. %d  (span %d)\n",
                  i < 5 ? "left " : "right", i % 5, (int)lo[i], (int)hi[i], span);
    if (span < MIN_SPAN) {
      Serial.printf("# WARNING: %s finger %d range only %d counts -> bad sensor/wiring or not moved\n",
                    i < 5 ? "left" : "right", i % 5, span);
    }
  }
}

void learnRanges() {
  Serial.println("# LEARNING: slowly open and close both hands fully, 3-4 times...");
  resetRanges();
  unsigned long start = millis();
  while (millis() - start < LEARN_MS) {
    updateSmoothed();
    for (int i = 0; i < 10; i++) updateRange(i);
    digitalWrite(LED_PIN, (millis() / 150) % 2);
    delay(10);
  }
  digitalWrite(LED_PIN, LOW);
  Serial.println("# Ranges learned:");
  printRanges();
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);
  for (int i = 0; i < 5; i++) { pinMode(LEFT_PINS[i], INPUT); pinMode(RIGHT_PINS[i], INPUT); }
  pinMode(BTN_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  for (int i = 0; i < 10; i++) smoothed[i] = readPin(pinFor(i));
  resetRanges();
}

void loop() {
  if (digitalRead(BTN_PIN) == LOW) {
    delay(50);
    if (digitalRead(BTN_PIN) == LOW) {
      while (digitalRead(BTN_PIN) == LOW) delay(10);
      learnRanges();
    }
  }
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'c') learnRanges();
    else if (c == 'r') { resetRanges(); Serial.println("# ranges reset"); }
    else if (c == 'p') printRanges();
    else if (c == 'v') { rawMode = !rawMode; Serial.println(rawMode ? "# raw view ON (send v to turn off)" : "# raw view OFF"); }
  }

  static unsigned long last = 0;
  unsigned long now = millis();
  if (now - last < PERIOD_MS) return;
  last = now;

  updateSmoothed();

  if (rawMode) {   // order: L thumb..pinky, R thumb..pinky
    Serial.print("# raw:");
    for (int i = 0; i < 10; i++) { Serial.print(' '); Serial.print((int)smoothed[i]); }
    Serial.println();
    return;
  }

  float norm[10];
  for (int i = 0; i < 10; i++) {
    float v = smoothed[i];
    float n = 0.0f;
    if (v < DEAD_RAW) {
      n = DEAD_IS_OPEN[i] ? 0.0f : 1.0f;
    } else {
      updateRange(i);
      float span = hi[i] - lo[i];
      if (span >= MIN_SPAN) {
        n = (v - lo[i]) / span;
        if (!BENT_IS_HIGHER) n = 1.0f - n;
      }
    }
    norm[i] = constrain(n, 0.0f, 1.0f);
  }

  Serial.printf("{\"left\":[%.2f,%.2f,%.2f,%.2f,%.2f],\"right\":[%.2f,%.2f,%.2f,%.2f,%.2f]}\n",
                norm[0], norm[1], norm[2], norm[3], norm[4],
                norm[5], norm[6], norm[7], norm[8], norm[9]);
}
