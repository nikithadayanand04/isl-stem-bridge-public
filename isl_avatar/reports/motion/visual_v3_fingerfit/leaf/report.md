# Visual loop check: leaf

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.135 | ≤ 0.15 | pass |
| left wrist error p90 | 0.156 | ≤ 0.3 | pass |
| left elbow height error median | 0.046 | ≤ 0.2 | pass |
| left peak height error | 0.102 | ≤ 0.2 | pass |
| right wrist error median | 0.062 | ≤ 0.15 | pass |
| right wrist error p90 | 0.116 | ≤ 0.3 | pass |
| right elbow height error median | 0.04 | ≤ 0.2 | pass |
| right peak height error | 0.041 | ≤ 0.2 | pass |
| right handshape error median | 0.307 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.135 | 0.156 |
| wrist height error signed | -0.083 | -0.053 |
| wrist sideways error signed | -0.081 | 0.015 |
| wrist height vs nose error signed | -0.087 | -0.048 |
| elbow height error | 0.046 | 0.071 |

Highest wrist point (y, shoulder widths): source 1.525, avatar 1.423, difference 0.102.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.062 | 0.116 |
| wrist height error signed | 0.045 | 0.09 |
| wrist sideways error signed | -0.011 | 0.04 |
| wrist height vs nose error signed | 0.049 | 0.079 |
| elbow height error | 0.04 | 0.124 |
| handshape error | 0.307 | 0.484 |

Highest wrist point (y, shoulder widths): source -0.14, avatar -0.099, difference 0.041.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
