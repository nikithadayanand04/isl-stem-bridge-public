# Visual loop check: computer

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.13 | ≤ 0.15 | pass |
| left wrist error p90 | 0.199 | ≤ 0.3 | pass |
| left elbow height error median | 0.038 | ≤ 0.2 | pass |
| left peak height error | 0.119 | ≤ 0.2 | pass |
| left handshape error median | 0.631 | ≤ 0.3 | FAIL |
| right wrist error median | 0.116 | ≤ 0.15 | pass |
| right wrist error p90 | 0.214 | ≤ 0.3 | pass |
| right elbow height error median | 0.117 | ≤ 0.2 | pass |
| right peak height error | 0.028 | ≤ 0.2 | pass |
| right handshape error median | 0.603 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.13 | 0.199 |
| wrist height error signed | 0.1 | 0.141 |
| wrist sideways error signed | -0.007 | 0.107 |
| wrist height vs nose error signed | 0.06 | 0.122 |
| elbow height error | 0.038 | 0.104 |
| handshape error | 0.631 | 1.828 |

Highest wrist point (y, shoulder widths): source -0.152, avatar -0.033, difference 0.119.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.116 | 0.214 |
| wrist height error signed | 0.086 | 0.196 |
| wrist sideways error signed | 0.008 | 0.112 |
| wrist height vs nose error signed | 0.049 | 0.132 |
| elbow height error | 0.117 | 0.167 |
| handshape error | 0.603 | 1.285 |

Highest wrist point (y, shoulder widths): source -0.088, avatar -0.061, difference 0.028.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
