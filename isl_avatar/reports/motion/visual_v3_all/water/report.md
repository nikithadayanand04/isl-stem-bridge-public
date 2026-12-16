# Visual loop check: water

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: PASS

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.085 | ≤ 0.15 | pass |
| left wrist error p90 | 0.085 | ≤ 0.3 | pass |
| left elbow height error median | 0.022 | ≤ 0.2 | pass |
| left peak height error | 0.018 | ≤ 0.2 | pass |
| right wrist error median | 0.033 | ≤ 0.15 | pass |
| right wrist error p90 | 0.213 | ≤ 0.3 | pass |
| right elbow height error median | 0.098 | ≤ 0.2 | pass |
| right peak height error | 0.017 | ≤ 0.2 | pass |
| right handshape error median | 0.212 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.085 | 0.085 |
| wrist height error signed | 0.04 | 0.04 |
| wrist sideways error signed | 0.074 | 0.074 |
| wrist height vs nose error signed | -0.019 | -0.019 |
| elbow height error | 0.022 | 0.04 |

Highest wrist point (y, shoulder widths): source 1.411, avatar 1.429, difference 0.018.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.033 | 0.213 |
| wrist height error signed | 0.017 | 0.136 |
| wrist sideways error signed | -0.002 | 0.029 |
| wrist height vs nose error signed | 0.065 | 0.112 |
| elbow height error | 0.098 | 0.145 |
| handshape error | 0.212 | 0.499 |

Highest wrist point (y, shoulder widths): source -0.665, avatar -0.648, difference 0.017.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
