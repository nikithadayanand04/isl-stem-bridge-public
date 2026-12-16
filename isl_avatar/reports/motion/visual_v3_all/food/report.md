# Visual loop check: food

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| right wrist error median | 0.164 | ≤ 0.15 | FAIL |
| right wrist error p90 | 0.27 | ≤ 0.3 | pass |
| right elbow height error median | 0.128 | ≤ 0.2 | pass |
| right peak height error | 0.137 | ≤ 0.2 | pass |
| right handshape error median | 0.346 | ≤ 0.3 | FAIL |

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.164 | 0.27 |
| wrist height error signed | -0.133 | 0.24 |
| wrist sideways error signed | 0.07 | 0.084 |
| wrist height vs nose error signed | -0.088 | 0.328 |
| elbow height error | 0.128 | 0.14 |
| handshape error | 0.346 | 0.533 |

Highest wrist point (y, shoulder widths): source 0.027, avatar -0.11, difference 0.137.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
