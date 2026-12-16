# Glove capture (Phase 3)

Flex-sensor gloves for finger bending plus a camera (OpenCV + MediaPipe) for arms, body, head and face,
producing motion the ISL avatar in `../isl_avatar` can use. Full plan and rules: [MASTER_PROMPT.md](MASTER_PROMPT.md).

**Start here: [live_demo/README.md](live_demo/README.md)** (both gloves + webcam driving the avatar live).

## Status (11 Dec 2026)

| Item | State |
| --- | --- |
| 10 sensors through the mux (`firmware/flex_mux_test/`) | Working (reported 4 Dec) |
| Right glove | Built: 5 sensors taped on a knitted glove, wired to the breadboard by jumpers |
| One hand over Wi-Fi (`Glove_One_Hand_Guide.pdf`) | Written 4 Dec. Sketch compiles for ESP32 Dev Module; receiver tested against a simulated glove; code copied out of the PDF compiles and runs. **Not yet run on the real glove** |
| Both gloves, one ESP32, USB serial (`firmware/isl_gloves/`, v3 adaptive range) | Done by the team; table of pins in [live_demo/README.md](live_demo/README.md) |
| Live demo: gloves + webcam -> avatar, hips to head with face (`live_demo/fusion_server5.py` + `index4.html`; the team's v4 kept) | Tested on sign videos as the camera (before/after numbers in live_demo/README.md) and with a fake glove; not yet tested with the real gloves or a live signer |
| Recording topic explanations (gloves + camera) and the avatar playing them | Built (`live_demo/`: Record, Explain a topic, review with `?review=1`); tested with a fake glove, not yet with the real gloves |
| Wrist boards, Wi-Fi for both hands | Not started (left pins are ADC2: no Wi-Fi) |

Glove fixes still to do (from the 4 Dec video): fix only the pin end of each sensor and let the tip slide in a
fabric sleeve (both ends are taped now); lay the thumb sensor along the back of the thumb; a cotton glove holds
the sensors better than a stretchy one; a connector at the wrist instead of long jumpers.

## One hand over Wi-Fi (no mux)

Everything (wiring, pin diagram, steps, troubleshooting and both programs, ready to copy) is in
**[Glove_One_Hand_Guide.pdf](Glove_One_Hand_Guide.pdf)**. The same code is in
`firmware/glove_wifi/glove_wifi.ino` (put the Wi-Fi name and password in your own copy; don't commit them)
and `receiver/glove_receiver.py`. Readings are saved to `receiver/sessions/` (git-ignored).

Pins: thumb VP (GPIO36), index D34, middle D35, ring D32, pinky D33; each sensor + rail to its row,
47k from the row to the - rail.

## Breadboard wiring with the mux (ESP32 DevKit V1 + CD74HC4067 + 10 flex sensors, 47 kΩ dividers)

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
