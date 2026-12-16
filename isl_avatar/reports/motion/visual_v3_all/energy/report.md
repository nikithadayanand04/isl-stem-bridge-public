# Visual loop check: energy

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.155 | ≤ 0.15 | FAIL |
| left wrist error p90 | 0.343 | ≤ 0.3 | FAIL |
| left elbow height error median | 0.022 | ≤ 0.2 | pass |
| left peak height error | 0.109 | ≤ 0.2 | pass |
| left handshape error median | 0.314 | ≤ 0.3 | FAIL |
| right wrist error median | 0.067 | ≤ 0.15 | pass |
| right wrist error p90 | 0.203 | ≤ 0.3 | pass |
| right elbow height error median | 0.032 | ≤ 0.2 | pass |
| right peak height error | 0.004 | ≤ 0.2 | pass |
| right handshape error median | 0.277 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.155 | 0.343 |
| wrist height error signed | 0.13 | 0.339 |
| wrist sideways error signed | -0.019 | 0.053 |
| wrist height vs nose error signed | 0.084 | 0.224 |
| elbow height error | 0.022 | 0.06 |
| handshape error | 0.314 | 0.672 |

Highest wrist point (y, shoulder widths): source 0.191, avatar 0.299, difference 0.109.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.067 | 0.203 |
| wrist height error signed | 0.051 | 0.127 |
| wrist sideways error signed | -0.005 | 0.036 |
| wrist height vs nose error signed | 0.011 | 0.092 |
| elbow height error | 0.032 | 0.088 |
| handshape error | 0.277 | 0.397 |

Highest wrist point (y, shoulder widths): source -0.081, avatar -0.085, difference 0.004.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
