# Visual loop check: computer

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.111 | ≤ 0.15 | pass |
| left wrist error p90 | 0.161 | ≤ 0.3 | pass |
| left elbow height error median | 0.052 | ≤ 0.2 | pass |
| left peak height error | 0.038 | ≤ 0.2 | pass |
| left handshape error median | 0.518 | ≤ 0.3 | FAIL |
| right wrist error median | 0.117 | ≤ 0.15 | pass |
| right wrist error p90 | 0.219 | ≤ 0.3 | pass |
| right elbow height error median | 0.131 | ≤ 0.2 | pass |
| right peak height error | 0.011 | ≤ 0.2 | pass |
| right handshape error median | 0.72 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.111 | 0.161 |
| wrist height error signed | 0.086 | 0.129 |
| wrist sideways error signed | 0.047 | 0.124 |
| wrist height vs nose error signed | 0.043 | 0.116 |
| elbow height error | 0.052 | 0.099 |
| handshape error | 0.518 | 1.394 |

Highest wrist point (y, shoulder widths): source -0.152, avatar -0.114, difference 0.038.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.117 | 0.219 |
| wrist height error signed | 0.111 | 0.188 |
| wrist sideways error signed | -0.03 | 0.042 |
| wrist height vs nose error signed | 0.065 | 0.139 |
| elbow height error | 0.131 | 0.176 |
| handshape error | 0.72 | 1.28 |

Highest wrist point (y, shoulder widths): source -0.088, avatar -0.1, difference 0.011.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
