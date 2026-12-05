# Visual loop check: leaf

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.14 | ≤ 0.15 | pass |
| left wrist error p90 | 0.153 | ≤ 0.3 | pass |
| left elbow height error median | 0.043 | ≤ 0.2 | pass |
| left peak height error | 0.073 | ≤ 0.2 | pass |
| right wrist error median | 0.073 | ≤ 0.15 | pass |
| right wrist error p90 | 0.106 | ≤ 0.3 | pass |
| right elbow height error median | 0.045 | ≤ 0.2 | pass |
| right peak height error | 0.042 | ≤ 0.2 | pass |
| right handshape error median | 0.36 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.14 | 0.153 |
| wrist height error signed | -0.085 | -0.062 |
| wrist sideways error signed | -0.086 | 0.02 |
| wrist height vs nose error signed | -0.092 | -0.057 |
| elbow height error | 0.043 | 0.07 |

Highest wrist point (y, shoulder widths): source 1.525, avatar 1.453, difference 0.073.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.073 | 0.106 |
| wrist height error signed | 0.062 | 0.093 |
| wrist sideways error signed | -0.013 | 0.027 |
| wrist height vs nose error signed | 0.063 | 0.092 |
| elbow height error | 0.045 | 0.119 |
| handshape error | 0.36 | 0.556 |

Highest wrist point (y, shoulder widths): source -0.14, avatar -0.099, difference 0.042.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
