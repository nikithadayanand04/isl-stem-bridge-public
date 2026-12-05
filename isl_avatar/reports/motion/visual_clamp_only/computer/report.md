# Visual loop check: computer

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.1 | ≤ 0.15 | pass |
| left wrist error p90 | 0.13 | ≤ 0.3 | pass |
| left elbow height error median | 0.047 | ≤ 0.2 | pass |
| left peak height error | 0.004 | ≤ 0.2 | pass |
| left handshape error median | 0.798 | ≤ 0.3 | FAIL |
| right wrist error median | 0.11 | ≤ 0.15 | pass |
| right wrist error p90 | 0.171 | ≤ 0.3 | pass |
| right elbow height error median | 0.131 | ≤ 0.2 | pass |
| right peak height error | 0.027 | ≤ 0.2 | pass |
| right handshape error median | 0.733 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.1 | 0.13 |
| wrist height error signed | 0.077 | 0.103 |
| wrist sideways error signed | 0.055 | 0.095 |
| wrist height vs nose error signed | 0.036 | 0.068 |
| elbow height error | 0.047 | 0.112 |
| handshape error | 0.798 | 1.472 |

Highest wrist point (y, shoulder widths): source -0.152, avatar -0.156, difference 0.004.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.11 | 0.171 |
| wrist height error signed | 0.099 | 0.124 |
| wrist sideways error signed | -0.03 | 0.077 |
| wrist height vs nose error signed | 0.052 | 0.115 |
| elbow height error | 0.131 | 0.188 |
| handshape error | 0.733 | 1.523 |

Highest wrist point (y, shoulder widths): source -0.088, avatar -0.115, difference 0.027.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
