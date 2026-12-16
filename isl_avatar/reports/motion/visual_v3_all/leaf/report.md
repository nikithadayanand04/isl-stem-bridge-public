# Visual loop check: leaf

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: PASS

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.133 | ≤ 0.15 | pass |
| left wrist error p90 | 0.15 | ≤ 0.3 | pass |
| left elbow height error median | 0.044 | ≤ 0.2 | pass |
| left peak height error | 0.096 | ≤ 0.2 | pass |
| right wrist error median | 0.065 | ≤ 0.15 | pass |
| right wrist error p90 | 0.119 | ≤ 0.3 | pass |
| right elbow height error median | 0.038 | ≤ 0.2 | pass |
| right peak height error | 0.05 | ≤ 0.2 | pass |
| right handshape error median | 0.284 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.133 | 0.15 |
| wrist height error signed | -0.084 | -0.051 |
| wrist sideways error signed | -0.079 | 0.017 |
| wrist height vs nose error signed | -0.078 | -0.041 |
| elbow height error | 0.044 | 0.069 |

Highest wrist point (y, shoulder widths): source 1.525, avatar 1.43, difference 0.096.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.065 | 0.119 |
| wrist height error signed | 0.047 | 0.092 |
| wrist sideways error signed | -0.011 | 0.038 |
| wrist height vs nose error signed | 0.049 | 0.086 |
| elbow height error | 0.038 | 0.124 |
| handshape error | 0.284 | 0.471 |

Highest wrist point (y, shoulder widths): source -0.14, avatar -0.09, difference 0.05.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
