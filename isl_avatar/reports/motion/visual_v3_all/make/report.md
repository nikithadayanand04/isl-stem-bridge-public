# Visual loop check: make

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.124 | ≤ 0.15 | pass |
| left wrist error p90 | 0.161 | ≤ 0.3 | pass |
| left elbow height error median | 0.036 | ≤ 0.2 | pass |
| left peak height error | 0.147 | ≤ 0.2 | pass |
| left handshape error median | 0.578 | ≤ 0.3 | FAIL |
| right wrist error median | 0.13 | ≤ 0.15 | pass |
| right wrist error p90 | 0.203 | ≤ 0.3 | pass |
| right elbow height error median | 0.022 | ≤ 0.2 | pass |
| right peak height error | 0.067 | ≤ 0.2 | pass |
| right handshape error median | 0.296 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.124 | 0.161 |
| wrist height error signed | 0.12 | 0.155 |
| wrist sideways error signed | -0.007 | 0.026 |
| wrist height vs nose error signed | 0.096 | 0.155 |
| elbow height error | 0.036 | 0.064 |
| handshape error | 0.578 | 1.024 |

Highest wrist point (y, shoulder widths): source 0.542, avatar 0.688, difference 0.147.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.13 | 0.203 |
| wrist height error signed | 0.114 | 0.186 |
| wrist sideways error signed | -0.06 | 0.011 |
| wrist height vs nose error signed | 0.081 | 0.167 |
| elbow height error | 0.022 | 0.054 |
| handshape error | 0.296 | 0.483 |

Highest wrist point (y, shoulder widths): source 0.281, avatar 0.349, difference 0.067.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
