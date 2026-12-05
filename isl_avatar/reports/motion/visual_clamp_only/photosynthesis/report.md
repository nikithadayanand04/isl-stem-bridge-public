# Visual loop check: photosynthesis

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.142 | ≤ 0.15 | pass |
| left wrist error p90 | 0.192 | ≤ 0.3 | pass |
| left elbow height error median | 0.042 | ≤ 0.2 | pass |
| left peak height error | 0.107 | ≤ 0.2 | pass |
| left handshape error median | 0.639 | ≤ 0.3 | FAIL |
| right wrist error median | 0.092 | ≤ 0.15 | pass |
| right wrist error p90 | 0.193 | ≤ 0.3 | pass |
| right elbow height error median | 0.041 | ≤ 0.2 | pass |
| right peak height error | 0.078 | ≤ 0.2 | pass |
| right handshape error median | 0.422 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.142 | 0.192 |
| wrist height error signed | 0.102 | 0.16 |
| wrist sideways error signed | 0.067 | 0.145 |
| wrist height vs nose error signed | 0.151 | 0.236 |
| elbow height error | 0.042 | 0.093 |
| handshape error | 0.639 | 3.186 |

Highest wrist point (y, shoulder widths): source -0.243, avatar -0.136, difference 0.107.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.092 | 0.193 |
| wrist height error signed | 0.052 | 0.132 |
| wrist sideways error signed | 0.022 | 0.149 |
| wrist height vs nose error signed | 0.116 | 0.2 |
| elbow height error | 0.041 | 0.116 |
| handshape error | 0.422 | 0.867 |

Highest wrist point (y, shoulder widths): source -0.711, avatar -0.789, difference 0.078.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
