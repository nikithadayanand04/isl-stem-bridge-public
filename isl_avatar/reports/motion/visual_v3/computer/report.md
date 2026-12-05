# Visual loop check: computer

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.134 | ≤ 0.15 | pass |
| left wrist error p90 | 0.193 | ≤ 0.3 | pass |
| left elbow height error median | 0.038 | ≤ 0.2 | pass |
| left peak height error | 0.115 | ≤ 0.2 | pass |
| left handshape error median | 0.82 | ≤ 0.3 | FAIL |
| right wrist error median | 0.121 | ≤ 0.15 | pass |
| right wrist error p90 | 0.22 | ≤ 0.3 | pass |
| right elbow height error median | 0.115 | ≤ 0.2 | pass |
| right peak height error | 0.027 | ≤ 0.2 | pass |
| right handshape error median | 0.666 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.134 | 0.193 |
| wrist height error signed | 0.102 | 0.143 |
| wrist sideways error signed | -0.011 | 0.125 |
| wrist height vs nose error signed | 0.06 | 0.111 |
| elbow height error | 0.038 | 0.103 |
| handshape error | 0.82 | 2.478 |

Highest wrist point (y, shoulder widths): source -0.152, avatar -0.037, difference 0.115.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.121 | 0.22 |
| wrist height error signed | 0.078 | 0.19 |
| wrist sideways error signed | 0.0 | 0.116 |
| wrist height vs nose error signed | 0.054 | 0.128 |
| elbow height error | 0.115 | 0.165 |
| handshape error | 0.666 | 1.357 |

Highest wrist point (y, shoulder widths): source -0.088, avatar -0.061, difference 0.027.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
