# Visual loop check: photosynthesis

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.141 | ≤ 0.15 | pass |
| left wrist error p90 | 0.193 | ≤ 0.3 | pass |
| left elbow height error median | 0.044 | ≤ 0.2 | pass |
| left peak height error | 0.147 | ≤ 0.2 | pass |
| left handshape error median | 0.598 | ≤ 0.3 | FAIL |
| right wrist error median | 0.093 | ≤ 0.15 | pass |
| right wrist error p90 | 0.184 | ≤ 0.3 | pass |
| right elbow height error median | 0.043 | ≤ 0.2 | pass |
| right peak height error | 0.076 | ≤ 0.2 | pass |
| right handshape error median | 0.279 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.141 | 0.193 |
| wrist height error signed | 0.104 | 0.161 |
| wrist sideways error signed | 0.068 | 0.138 |
| wrist height vs nose error signed | 0.154 | 0.234 |
| elbow height error | 0.044 | 0.096 |
| handshape error | 0.598 | 2.883 |

Highest wrist point (y, shoulder widths): source -0.243, avatar -0.095, difference 0.147.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.093 | 0.184 |
| wrist height error signed | 0.049 | 0.114 |
| wrist sideways error signed | 0.026 | 0.151 |
| wrist height vs nose error signed | 0.108 | 0.189 |
| elbow height error | 0.043 | 0.111 |
| handshape error | 0.279 | 0.715 |

Highest wrist point (y, shoulder widths): source -0.711, avatar -0.787, difference 0.076.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
