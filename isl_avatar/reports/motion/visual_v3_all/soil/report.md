# Visual loop check: soil

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.17 | ≤ 0.15 | FAIL |
| left wrist error p90 | 0.237 | ≤ 0.3 | pass |
| left elbow height error median | 0.018 | ≤ 0.2 | pass |
| left peak height error | 0.057 | ≤ 0.2 | pass |
| left handshape error median | 0.852 | ≤ 0.3 | FAIL |
| right wrist error median | 0.12 | ≤ 0.15 | pass |
| right wrist error p90 | 0.228 | ≤ 0.3 | pass |
| right elbow height error median | 0.034 | ≤ 0.2 | pass |
| right peak height error | 0.067 | ≤ 0.2 | pass |
| right handshape error median | 0.494 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.17 | 0.237 |
| wrist height error signed | 0.159 | 0.212 |
| wrist sideways error signed | 0.039 | 0.1 |
| wrist height vs nose error signed | 0.17 | 0.236 |
| elbow height error | 0.018 | 0.057 |
| handshape error | 0.852 | 8.0 |

Highest wrist point (y, shoulder widths): source -0.038, avatar 0.019, difference 0.057.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.12 | 0.228 |
| wrist height error signed | 0.095 | 0.217 |
| wrist sideways error signed | -0.01 | 0.074 |
| wrist height vs nose error signed | 0.119 | 0.22 |
| elbow height error | 0.034 | 0.103 |
| handshape error | 0.494 | 2.481 |

Highest wrist point (y, shoulder widths): source -0.159, avatar -0.092, difference 0.067.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
