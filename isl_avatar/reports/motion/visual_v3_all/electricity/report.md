# Visual loop check: electricity

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: PASS

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.1 | ≤ 0.15 | pass |
| left wrist error p90 | 0.1 | ≤ 0.3 | pass |
| left elbow height error median | 0.014 | ≤ 0.2 | pass |
| left peak height error | 0.003 | ≤ 0.2 | pass |
| right wrist error median | 0.064 | ≤ 0.15 | pass |
| right wrist error p90 | 0.252 | ≤ 0.3 | pass |
| right elbow height error median | 0.044 | ≤ 0.2 | pass |
| right peak height error | 0.063 | ≤ 0.2 | pass |
| right handshape error median | 0.261 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.1 | 0.1 |
| wrist height error signed | 0.046 | 0.046 |
| wrist sideways error signed | 0.088 | 0.088 |
| wrist height vs nose error signed | -0.033 | -0.033 |
| elbow height error | 0.014 | 0.041 |

Highest wrist point (y, shoulder widths): source 1.427, avatar 1.424, difference 0.003.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.064 | 0.252 |
| wrist height error signed | -0.035 | 0.213 |
| wrist sideways error signed | -0.018 | 0.009 |
| wrist height vs nose error signed | -0.057 | 0.139 |
| elbow height error | 0.044 | 0.072 |
| handshape error | 0.261 | 0.522 |

Highest wrist point (y, shoulder widths): source -0.889, avatar -0.952, difference 0.063.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
