# Glove capture (Phase 3)

Flex-sensor gloves for finger bending plus a camera (OpenCV + MediaPipe) for arms, body, head and face,
producing motion the ISL avatar in `../isl_avatar` can use. Full plan and rules: [MASTER_PROMPT.md](MASTER_PROMPT.md).

## Status (2 Dec 2026)

| Item | State |
| --- | --- |
| Test sketch (`firmware/flex_mux_test/`) | Compiles and uploads; calibration, connection check, angle stream |
| 3.3 V on the + rail | Working (GPIO34 on the + rail read 4094) |
| Mux pin 1 wired to the + rail | Found and removed |
| 10 sensors through the mux | **Not working yet**: all channels rise and fall together, so GPIO34 is still floating |
| Gloves, wrist boards, Wi-Fi streaming, camera, fusion | Not started |

**Next check:** put the GPIO34 wire straight into Sensor 1's row. A steady ~2600 that drops when bent means
the sensors are fine and the mux is at fault. Then check: pin 15 → – rail, pin 24 → + rail, pin 12 → – rail,
chip notch at the pin 1/24 end, select wires GPIO16→10, 17→11, 18→14, 19→13 (count rows carefully).
Done when the connection check prints `10/10 sensors OK`.

## Breadboard wiring (ESP32 DevKit V1 + CD74HC4067 + 10 flex sensors, 47 kΩ dividers)

| From | To |
| --- | --- |
| ESP32 3V3 | + rail |
| ESP32 GND | – rail |
| Mux 24 (VCC) | + rail |
| Mux 12 (GND), 15 (EN, active low), 16–21 (unused C15–C10) | – rail |
| Mux 1 (SIG) | GPIO34 only |
| GPIO16 / 17 / 18 / 19 | Mux 10 (S0) / 11 (S1) / 14 (S2) / 13 (S3) |
| Sensor wire A | + rail |
| Sensor wire B | own row + 47 kΩ to – rail + jumper to its mux channel |

Mux channel pins: C0 = 9, C1 = 8, C2 = 7, C3 = 6, C4 = 5, C5 = 4, C6 = 3, C7 = 2, C8 = 23, C9 = 22.
Right hand thumb → pinky = C0–C4, left hand = C5–C9.

## Planned final design

One ESP32 per wrist, 5 sensors straight to **ADC1** pins (GPIO32, 33, 34, 35, 36, 39; ADC2 stops working with
Wi-Fi on), Wi-Fi UDP to the laptop, power bank, sensors in fabric pockets on the back of each finger fixed only
at the base, 6-pin connector at the wrist. Details in [MASTER_PROMPT.md](MASTER_PROMPT.md) section 3.

Recordings go in `sessions/` (git-ignored: they show people). Wi-Fi passwords go in `secrets.h` (git-ignored).
