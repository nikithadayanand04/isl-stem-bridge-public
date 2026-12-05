# Visual loop check: magnet_sign_2

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.115 | ≤ 0.15 | pass |
| left wrist error p90 | 0.196 | ≤ 0.3 | pass |
| left elbow height error median | 0.04 | ≤ 0.2 | pass |
| left peak height error | 0.066 | ≤ 0.2 | pass |
| left handshape error median | 0.361 | ≤ 0.3 | FAIL |
| right wrist error median | 0.145 | ≤ 0.15 | pass |
| right wrist error p90 | 0.185 | ≤ 0.3 | pass |
| right elbow height error median | 0.014 | ≤ 0.2 | pass |
| right peak height error | 0.075 | ≤ 0.2 | pass |
| right handshape error median | 0.357 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.115 | 0.196 |
| wrist height error signed | 0.106 | 0.187 |
| wrist sideways error signed | -0.01 | 0.071 |
| wrist height vs nose error signed | 0.145 | 0.275 |
| elbow height error | 0.04 | 0.085 |
| handshape error | 0.361 | 0.551 |

Highest wrist point (y, shoulder widths): source 0.435, avatar 0.501, difference 0.066.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.145 | 0.185 |
| wrist height error signed | 0.104 | 0.139 |
| wrist sideways error signed | 0.086 | 0.152 |
| wrist height vs nose error signed | 0.143 | 0.204 |
| elbow height error | 0.014 | 0.033 |
| handshape error | 0.357 | 0.75 |

Highest wrist point (y, shoulder widths): source 0.426, avatar 0.501, difference 0.075.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
