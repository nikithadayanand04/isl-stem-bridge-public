# Visual loop check: magnet

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.116 | ≤ 0.15 | pass |
| left wrist error p90 | 0.224 | ≤ 0.3 | pass |
| left elbow height error median | 0.075 | ≤ 0.2 | pass |
| left peak height error | 0.017 | ≤ 0.2 | pass |
| left handshape error median | 0.327 | ≤ 0.3 | FAIL |
| right wrist error median | 0.109 | ≤ 0.15 | pass |
| right wrist error p90 | 0.159 | ≤ 0.3 | pass |
| right elbow height error median | 0.021 | ≤ 0.2 | pass |
| right peak height error | 0.097 | ≤ 0.2 | pass |
| right handshape error median | 0.257 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.116 | 0.224 |
| wrist height error signed | 0.079 | 0.187 |
| wrist sideways error signed | 0.001 | 0.083 |
| wrist height vs nose error signed | 0.109 | 0.202 |
| elbow height error | 0.075 | 0.182 |
| handshape error | 0.327 | 0.85 |

Highest wrist point (y, shoulder widths): source 0.015, avatar 0.032, difference 0.017.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.109 | 0.159 |
| wrist height error signed | 0.072 | 0.125 |
| wrist sideways error signed | 0.012 | 0.089 |
| wrist height vs nose error signed | 0.092 | 0.16 |
| elbow height error | 0.021 | 0.126 |
| handshape error | 0.257 | 0.394 |

Highest wrist point (y, shoulder widths): source -0.431, avatar -0.527, difference 0.097.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
