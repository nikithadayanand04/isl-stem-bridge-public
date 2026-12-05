# Visual loop check: computer

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.129 | ≤ 0.15 | pass |
| left wrist error p90 | 0.187 | ≤ 0.3 | pass |
| left elbow height error median | 0.038 | ≤ 0.2 | pass |
| left peak height error | 0.024 | ≤ 0.2 | pass |
| left handshape error median | 0.832 | ≤ 0.3 | FAIL |
| right wrist error median | 0.129 | ≤ 0.15 | pass |
| right wrist error p90 | 0.232 | ≤ 0.3 | pass |
| right elbow height error median | 0.116 | ≤ 0.2 | pass |
| right peak height error | 0.066 | ≤ 0.2 | pass |
| right handshape error median | 0.654 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.129 | 0.187 |
| wrist height error signed | 0.09 | 0.144 |
| wrist sideways error signed | -0.011 | 0.122 |
| wrist height vs nose error signed | 0.056 | 0.091 |
| elbow height error | 0.038 | 0.116 |
| handshape error | 0.832 | 2.777 |

Highest wrist point (y, shoulder widths): source -0.152, avatar -0.176, difference 0.024.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.129 | 0.232 |
| wrist height error signed | 0.106 | 0.225 |
| wrist sideways error signed | 0.012 | 0.117 |
| wrist height vs nose error signed | 0.061 | 0.211 |
| elbow height error | 0.116 | 0.172 |
| handshape error | 0.654 | 1.352 |

Highest wrist point (y, shoulder widths): source -0.088, avatar -0.022, difference 0.066.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
