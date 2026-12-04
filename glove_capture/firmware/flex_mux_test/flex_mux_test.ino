// Flex sensor test: 10 flex sensors -> CD74HC4067 mux -> ESP32 GPIO34.
// Raw view, two-point calibration saved in flash, connection check, and an angle stream for Blender.
// Wiring and status: ../../README.md. Serial Monitor 115200 baud, "No line ending".
// Commands: r=raw  a=angles  s=capture STRAIGHT  b=capture BENT  c=connection check  x=clear  h=help
#include <Preferences.h>

const int S_PINS[4] = {16, 17, 18, 19};   // S0..S3 -> mux pins 10, 11, 14, 13
const int SIG = 34;                        // mux pin 1 (COM)
const int N = 10;                          // sensors on C0..C9

int straightV[N], bentV[N];
float smoothV[N];
bool calibrated = false;
char mode = 'r';                           // 'r' raw, 'a' angles
Preferences prefs;

void selectChannel(int ch) {
  for (int i = 0; i < 4; i++) digitalWrite(S_PINS[i], (ch >> i) & 1);
}

int readChannel(int ch) {
  selectChannel(ch);
  delayMicroseconds(100);                  // let the mux settle
  analogRead(SIG);                         // discard first read
  long sum = 0;
  for (int i = 0; i < 8; i++) sum += analogRead(SIG);
  return sum / 8;
}

void captureAll(int *dst) {                // ~1 s average, hold still
  long acc[N] = {0};
  const int K = 20;
  for (int k = 0; k < K; k++) {
    for (int c = 0; c < N; c++) acc[c] += readChannel(c);
    delay(50);
  }
  for (int c = 0; c < N; c++) dst[c] = acc[c] / K;
}

void saveCal() {
  prefs.begin("flexcal", false);
  prefs.putBytes("s", straightV, sizeof(straightV));
  prefs.putBytes("b", bentV, sizeof(bentV));
  prefs.end();
}

bool loadCal() {
  prefs.begin("flexcal", true);
  bool ok = prefs.getBytesLength("s") == sizeof(straightV) &&
            prefs.getBytesLength("b") == sizeof(bentV);
  if (ok) {
    prefs.getBytes("s", straightV, sizeof(straightV));
    prefs.getBytes("b", bentV, sizeof(bentV));
  }
  prefs.end();
  return ok;
}

void checkReport() {
  Serial.println("\n--- Connection check ---");
  int good = 0;
  for (int c = 0; c < N; c++) {
    int s = straightV[c], b = bentV[c], d = abs(s - b);
    Serial.printf("S%-2d (C%d): straight %4d  bent %4d  ", c + 1, c, s, b);
    if (s < 50 && b < 50)          Serial.println("FAIL - stuck at 0: no 3.3V or jumper not on mux pin");
    else if (s > 4040 && b > 4040) Serial.println("FAIL - stuck high: resistor not reaching GND");
    else if (d < 200)              Serial.println("FAIL - barely changes: wrong mux pin or bent wrong way");
    else { Serial.printf("OK (change %d)\n", d); good++; }
  }
  Serial.printf("%d/%d sensors OK\n\n", good, N);
}

void printHelp() {
  Serial.println("\nCommands: r=raw  a=angles  s=capture STRAIGHT  b=capture BENT");
  Serial.println("          c=connection check  x=clear calibration  h=help\n");
}

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 4; i++) pinMode(S_PINS[i], OUTPUT);
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);          // 0 - 3.3 V range
  calibrated = loadCal();
  for (int c = 0; c < N; c++) smoothV[c] = readChannel(c);
  delay(500);
  Serial.println(calibrated ? "Calibration loaded." : "Not calibrated: press s, then b.");
  printHelp();
}

void loop() {
  if (Serial.available()) {
    char k = Serial.read();
    if (k == 'r' || k == 'a') mode = k;
    else if (k == 's') { Serial.println("Hold ALL sensors STRAIGHT..."); delay(1000);
                         captureAll(straightV); Serial.println("Straight captured. Now press b."); }
    else if (k == 'b') { Serial.println("Hold ALL sensors BENT (~90 deg)..."); delay(1000);
                         captureAll(bentV); calibrated = true; saveCal();
                         Serial.println("Bent captured and saved."); checkReport(); }
    else if (k == 'c') { if (calibrated) checkReport(); else Serial.println("Calibrate first (s, then b)."); }
    else if (k == 'x') { prefs.begin("flexcal", false); prefs.clear(); prefs.end();
                         calibrated = false; Serial.println("Calibration cleared."); }
    else if (k == 'h') printHelp();
  }

  for (int c = 0; c < N; c++) smoothV[c] = 0.7f * smoothV[c] + 0.3f * readChannel(c);

  if (mode == 'r') {
    for (int c = 0; c < N; c++) Serial.printf("S%d:%4d  ", c + 1, (int)smoothV[c]);
    Serial.println();
  } else {
    if (!calibrated) { Serial.println("Calibrate first (s, then b)."); delay(500); return; }
    Serial.print("A");                     // CSV line for Blender: A,ang1,...,ang10
    for (int c = 0; c < N; c++) {
      float span = bentV[c] - straightV[c];
      float ang = (span == 0) ? 0 : (smoothV[c] - straightV[c]) / span * 90.0f;
      Serial.printf(",%.1f", constrain(ang, 0.0f, 90.0f));
    }
    Serial.println();
  }
  delay(mode == 'r' ? 150 : 20);           // ~50 Hz in angle mode
}
