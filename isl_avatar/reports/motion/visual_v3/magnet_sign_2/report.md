# Visual loop check: magnet_sign_2

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.13 | ≤ 0.15 | pass |
| left wrist error p90 | 0.199 | ≤ 0.3 | pass |
| left elbow height error median | 0.035 | ≤ 0.2 | pass |
| left peak height error | 0.072 | ≤ 0.2 | pass |
| left handshape error median | 0.279 | ≤ 0.3 | pass |
| right wrist error median | 0.143 | ≤ 0.15 | pass |
| right wrist error p90 | 0.185 | ≤ 0.3 | pass |
| right elbow height error median | 0.015 | ≤ 0.2 | pass |
| right peak height error | 0.1 | ≤ 0.2 | pass |
| right handshape error median | 0.331 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.13 | 0.199 |
| wrist height error signed | 0.117 | 0.193 |
| wrist sideways error signed | -0.0 | 0.072 |
| wrist height vs nose error signed | 0.158 | 0.252 |
| elbow height error | 0.035 | 0.081 |
| handshape error | 0.279 | 0.491 |

Highest wrist point (y, shoulder widths): source 0.435, avatar 0.507, difference 0.072.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.143 | 0.185 |
| wrist height error signed | 0.101 | 0.137 |
| wrist sideways error signed | 0.088 | 0.129 |
| wrist height vs nose error signed | 0.138 | 0.195 |
| elbow height error | 0.015 | 0.03 |
| handshape error | 0.331 | 0.621 |

Highest wrist point (y, shoulder widths): source 0.426, avatar 0.526, difference 0.1.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
