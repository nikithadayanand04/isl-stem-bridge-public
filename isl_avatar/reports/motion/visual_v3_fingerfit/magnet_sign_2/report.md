# Visual loop check: magnet_sign_2

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: PASS

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.118 | ≤ 0.15 | pass |
| left wrist error p90 | 0.173 | ≤ 0.3 | pass |
| left elbow height error median | 0.037 | ≤ 0.2 | pass |
| left peak height error | 0.068 | ≤ 0.2 | pass |
| left handshape error median | 0.281 | ≤ 0.3 | pass |
| right wrist error median | 0.132 | ≤ 0.15 | pass |
| right wrist error p90 | 0.174 | ≤ 0.3 | pass |
| right elbow height error median | 0.02 | ≤ 0.2 | pass |
| right peak height error | 0.088 | ≤ 0.2 | pass |
| right handshape error median | 0.283 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.118 | 0.173 |
| wrist height error signed | 0.113 | 0.165 |
| wrist sideways error signed | 0.003 | 0.07 |
| wrist height vs nose error signed | 0.148 | 0.238 |
| elbow height error | 0.037 | 0.077 |
| handshape error | 0.281 | 0.415 |

Highest wrist point (y, shoulder widths): source 0.435, avatar 0.503, difference 0.068.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.132 | 0.174 |
| wrist height error signed | 0.1 | 0.143 |
| wrist sideways error signed | 0.077 | 0.12 |
| wrist height vs nose error signed | 0.135 | 0.217 |
| elbow height error | 0.02 | 0.032 |
| handshape error | 0.283 | 0.67 |

Highest wrist point (y, shoulder widths): source 0.426, avatar 0.514, difference 0.088.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
