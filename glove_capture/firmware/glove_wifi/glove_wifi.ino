// ISL STEM Bridge - one glove (5 flex sensors) -> ESP32 -> Wi-Fi -> laptop
// No mux: each sensor has its own ESP32 pin. Board: "ESP32 Dev Module".
// Serial Monitor: 115200 baud, "No line ending".
// Commands: s = straight, b = bent (fist), c = check, x = clear, v = view on/off

#include <WiFi.h>
#include <WiFiUdp.h>
#include <Preferences.h>

// ===================== CHANGE THESE =====================
#define WIFI_SSID "your-network-name"   // 2.4 GHz network or phone hotspot
#define WIFI_PASS "your-password"
#define HAND      "R"                   // "R" = right glove, "L" = left glove
// ========================================================

const int N = 5;
// Thumb, index, middle, ring, pinky. ADC1 pins only (ADC2 stops working with
// Wi-Fi). On the DevKit header, below EN: VP(36), VN(39, unused), D34, D35,
// D32, D33.
const int PINS[N] = {36, 34, 35, 32, 33};
const char *NAMES[N] = {"thumb", "index", "middle", "ring", "pinky"};

const uint16_t DATA_PORT = 4210;   // the laptop listens here
const uint16_t CMD_PORT  = 4211;   // the ESP32 listens here
const uint32_t PERIOD_MS = 20;     // 50 readings per second

WiFiUDP udp;
Preferences prefs;
IPAddress laptop;
bool haveLaptop = false, wifiUp = false, serialView = true;
bool calibrated = false;
int straightV[N], bentV[N];
uint32_t seq = 0, lastSend = 0, lastView = 0;

// ---------- reading ----------
int readPin(int pin) {
  analogRead(pin);                       // throw away the first read
  long sum = 0;
  for (int i = 0; i < 8; i++) sum += analogRead(pin);
  return sum / 8;
}

float angle(int c, int raw) {            // 0 = straight, 90 = fist, -1 = no cal
  if (!calibrated) return -1;
  float span = bentV[c] - straightV[c];
  if (span == 0) return -1;
  return constrain((raw - straightV[c]) / span * 90.0f, 0.0f, 90.0f);
}

// ---------- messages (Serial + laptop) ----------
void say(const char *fmt, ...) {
  char buf[200];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(buf, sizeof(buf), fmt, ap);
  va_end(ap);
  Serial.println(buf);
  if (wifiUp) {
    udp.beginPacket(haveLaptop ? laptop : WiFi.broadcastIP(), DATA_PORT);
    udp.printf("#%s %s", HAND, buf);
    udp.endPacket();
  }
}

// ---------- calibration ----------
void captureAll(int *dst) {              // about 1 second average: hold still
  long acc[N] = {0};
  for (int k = 0; k < 20; k++) {
    for (int c = 0; c < N; c++) acc[c] += readPin(PINS[c]);
    delay(50);
  }
  for (int c = 0; c < N; c++) dst[c] = acc[c] / 20;
}

void saveCal() {
  prefs.begin("glove", false);
  prefs.putBytes("s", straightV, sizeof(straightV));
  prefs.putBytes("b", bentV, sizeof(bentV));
  prefs.end();
}

bool loadCal() {
  prefs.begin("glove", true);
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
  say("--- Connection check (%s hand) ---", HAND);
  int good = 0;
  for (int c = 0; c < N; c++) {
    int s = straightV[c], b = bentV[c], d = abs(s - b);
    const char *v;
    if (s < 50 && b < 50)          v = "FAIL: stuck at 0 (no 3.3V or wrong pin)";
    else if (s > 4040 && b > 4040) v = "FAIL: stuck high (resistor not on GND)";
    else if (d < 200)              v = "FAIL: barely changes (bent wrong way?)";
    else { v = "OK"; good++; }
    say("%-6s GPIO%-2d straight %4d bent %4d change %4d  %s",
        NAMES[c], PINS[c], s, b, d, v);
  }
  say("%d/%d sensors OK", good, N);
}

void help() {
  say("Commands: s=straight b=bent(fist) c=check x=clear v=view h=help");
}

void handle(char k) {
  if (k == 's') {
    say("Hold the hand OPEN, fingers straight...");
    delay(1000);
    captureAll(straightV);
    say("Straight saved. Now make a FIST and press b.");
  } else if (k == 'b') {
    say("Hold a FIST...");
    delay(1000);
    captureAll(bentV);
    calibrated = true;
    saveCal();
    say("Bent saved.");
    checkReport();
  } else if (k == 'c') {
    if (calibrated) checkReport(); else say("Not calibrated: press s, then b.");
  } else if (k == 'x') {
    prefs.begin("glove", false); prefs.clear(); prefs.end();
    calibrated = false;
    say("Calibration cleared.");
  } else if (k == 'v') {
    serialView = !serialView;
  } else if (k == 'h') {
    help();
  }
}

// ---------- setup ----------
void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);        // full 0 to 3.3 V range
  calibrated = loadCal();
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);                  // steadier timing
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);      // connects in the background
  delay(300);
  Serial.printf("\nGlove %s: %s\n", HAND,
                calibrated ? "calibration loaded" : "not calibrated (s, then b)");
  Serial.printf("Connecting to Wi-Fi \"%s\"...\n", WIFI_SSID);
  help();
}

// ---------- loop ----------
void loop() {
  // 1. Wi-Fi state
  bool up = WiFi.status() == WL_CONNECTED;
  if (up && !wifiUp) {
    wifiUp = true;
    udp.begin(CMD_PORT);
    say("Wi-Fi connected. ESP32 address %s. Waiting for the laptop...",
        WiFi.localIP().toString().c_str());
  } else if (!up && wifiUp) {
    wifiUp = false;
    haveLaptop = false;
    Serial.println("Wi-Fi lost, reconnecting...");
  }

  // 2. Commands from USB
  while (Serial.available()) handle(Serial.read());

  // 3. Commands from the laptop (any packet also tells us its address)
  if (wifiUp && udp.parsePacket() > 0) {
    char buf[32] = {0};
    udp.read(buf, sizeof(buf) - 1);
    if (!haveLaptop || udp.remoteIP() != laptop) {
      laptop = udp.remoteIP();
      haveLaptop = true;
      say("Laptop found at %s. Streaming.", laptop.toString().c_str());
    }
    if (strcmp(buf, "hello") != 0) handle(buf[0]);
  }

  // 4. Read the sensors and send, 50 times a second
  uint32_t now = millis();
  if (now - lastSend < PERIOD_MS) return;
  lastSend = now;
  int raw[N];
  for (int c = 0; c < N; c++) raw[c] = readPin(PINS[c]);

  // Packet: HAND,seq,ms,5 raw values (0-4095),5 angles (0-90, -1 = no cal)
  char line[160];
  int n = snprintf(line, sizeof(line), "%s,%lu,%lu", HAND,
                   (unsigned long)seq++, (unsigned long)now);
  for (int c = 0; c < N; c++)
    n += snprintf(line + n, sizeof(line) - n, ",%d", raw[c]);
  for (int c = 0; c < N; c++)
    n += snprintf(line + n, sizeof(line) - n, ",%.1f", angle(c, raw[c]));

  if (wifiUp) {
    udp.beginPacket(haveLaptop ? laptop : WiFi.broadcastIP(), DATA_PORT);
    udp.write((const uint8_t *)line, n);
    udp.endPacket();
  }

  // 5. Show the values on the Serial Monitor (slower, so it is readable)
  if (serialView && now - lastView >= 150) {
    lastView = now;
    for (int c = 0; c < N; c++) {
      if (calibrated)
        Serial.printf("%s:%4d %3.0fdeg  ", NAMES[c], raw[c], angle(c, raw[c]));
      else
        Serial.printf("%s:%4d  ", NAMES[c], raw[c]);
    }
    Serial.println(!wifiUp ? "[no wifi]"
                   : haveLaptop ? "[streaming]" : "[wifi, waiting for laptop]");
  }
}
