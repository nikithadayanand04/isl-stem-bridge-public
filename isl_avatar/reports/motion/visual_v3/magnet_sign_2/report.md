# Visual loop check: magnet_sign_2

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: PASS

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.119 | ≤ 0.15 | pass |
| left wrist error p90 | 0.177 | ≤ 0.3 | pass |
| left elbow height error median | 0.036 | ≤ 0.2 | pass |
| left peak height error | 0.069 | ≤ 0.2 | pass |
| left handshape error median | 0.297 | ≤ 0.3 | pass |
| right wrist error median | 0.133 | ≤ 0.15 | pass |
| right wrist error p90 | 0.18 | ≤ 0.3 | pass |
| right elbow height error median | 0.017 | ≤ 0.2 | pass |
| right peak height error | 0.089 | ≤ 0.2 | pass |
| right handshape error median | 0.258 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.119 | 0.177 |
| wrist height error signed | 0.111 | 0.166 |
| wrist sideways error signed | 0.002 | 0.073 |
| wrist height vs nose error signed | 0.147 | 0.238 |
| elbow height error | 0.036 | 0.079 |
| handshape error | 0.297 | 0.592 |

Highest wrist point (y, shoulder widths): source 0.435, avatar 0.504, difference 0.069.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.133 | 0.18 |
| wrist height error signed | 0.1 | 0.141 |
| wrist sideways error signed | 0.08 | 0.122 |
| wrist height vs nose error signed | 0.137 | 0.214 |
| elbow height error | 0.017 | 0.033 |
| handshape error | 0.258 | 0.66 |

Highest wrist point (y, shoulder widths): source 0.426, avatar 0.515, difference 0.089.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
