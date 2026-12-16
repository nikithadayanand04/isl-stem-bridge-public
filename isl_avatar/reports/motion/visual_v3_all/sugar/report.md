# Visual loop check: sugar

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.161 | ≤ 0.15 | FAIL |
| left wrist error p90 | 0.169 | ≤ 0.3 | pass |
| left elbow height error median | 0.072 | ≤ 0.2 | pass |
| left peak height error | 0.083 | ≤ 0.2 | pass |
| right wrist error median | 0.075 | ≤ 0.15 | pass |
| right wrist error p90 | 0.167 | ≤ 0.3 | pass |
| right elbow height error median | 0.019 | ≤ 0.2 | pass |
| right peak height error | 0.057 | ≤ 0.2 | pass |
| right handshape error median | 0.743 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.161 | 0.169 |
| wrist height error signed | -0.112 | -0.074 |
| wrist sideways error signed | 0.092 | 0.113 |
| wrist height vs nose error signed | -0.064 | -0.058 |
| elbow height error | 0.072 | 0.135 |

Highest wrist point (y, shoulder widths): source 1.527, avatar 1.445, difference 0.083.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.075 | 0.167 |
| wrist height error signed | 0.063 | 0.133 |
| wrist sideways error signed | -0.04 | 0.006 |
| wrist height vs nose error signed | 0.052 | 0.171 |
| elbow height error | 0.019 | 0.074 |
| handshape error | 0.743 | 1.011 |

Highest wrist point (y, shoulder widths): source -0.12, avatar -0.063, difference 0.057.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
