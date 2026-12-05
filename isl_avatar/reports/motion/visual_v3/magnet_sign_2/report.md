# Visual loop check: magnet_sign_2

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.118 | ≤ 0.15 | pass |
| left wrist error p90 | 0.158 | ≤ 0.3 | pass |
| left elbow height error median | 0.037 | ≤ 0.2 | pass |
| left peak height error | 0.065 | ≤ 0.2 | pass |
| left handshape error median | 0.308 | ≤ 0.3 | FAIL |
| right wrist error median | 0.136 | ≤ 0.15 | pass |
| right wrist error p90 | 0.179 | ≤ 0.3 | pass |
| right elbow height error median | 0.018 | ≤ 0.2 | pass |
| right peak height error | 0.092 | ≤ 0.2 | pass |
| right handshape error median | 0.272 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.118 | 0.158 |
| wrist height error signed | 0.111 | 0.154 |
| wrist sideways error signed | -0.0 | 0.073 |
| wrist height vs nose error signed | 0.146 | 0.205 |
| elbow height error | 0.037 | 0.079 |
| handshape error | 0.308 | 0.489 |

Highest wrist point (y, shoulder widths): source 0.435, avatar 0.5, difference 0.065.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.136 | 0.179 |
| wrist height error signed | 0.1 | 0.134 |
| wrist sideways error signed | 0.081 | 0.12 |
| wrist height vs nose error signed | 0.134 | 0.216 |
| elbow height error | 0.018 | 0.031 |
| handshape error | 0.272 | 0.579 |

Highest wrist point (y, shoulder widths): source 0.426, avatar 0.518, difference 0.092.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
