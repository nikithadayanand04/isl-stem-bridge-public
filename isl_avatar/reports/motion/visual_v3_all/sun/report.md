# Visual loop check: sun

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| right wrist error median | 0.13 | ≤ 0.15 | pass |
| right wrist error p90 | 0.178 | ≤ 0.3 | pass |
| right elbow height error median | 0.065 | ≤ 0.2 | pass |
| right peak height error | 0.145 | ≤ 0.2 | pass |
| right handshape error median | 0.575 | ≤ 0.3 | FAIL |

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.13 | 0.178 |
| wrist height error signed | -0.104 | 0.169 |
| wrist sideways error signed | -0.031 | 0.011 |
| wrist height vs nose error signed | -0.091 | 0.106 |
| elbow height error | 0.065 | 0.094 |
| handshape error | 0.575 | 0.739 |

Highest wrist point (y, shoulder widths): source -1.079, avatar -1.224, difference 0.145.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
