# Visual loop check: grow_plants

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.095 | ≤ 0.15 | pass |
| left wrist error p90 | 0.133 | ≤ 0.3 | pass |
| left elbow height error median | 0.065 | ≤ 0.2 | pass |
| left peak height error | 0.074 | ≤ 0.2 | pass |
| left handshape error median | 0.514 | ≤ 0.3 | FAIL |
| right wrist error median | 0.114 | ≤ 0.15 | pass |
| right wrist error p90 | 0.203 | ≤ 0.3 | pass |
| right elbow height error median | 0.081 | ≤ 0.2 | pass |
| right peak height error | 0.099 | ≤ 0.2 | pass |
| right handshape error median | 0.286 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.095 | 0.133 |
| wrist height error signed | 0.09 | 0.131 |
| wrist sideways error signed | 0.019 | 0.045 |
| wrist height vs nose error signed | 0.078 | 0.108 |
| elbow height error | 0.065 | 0.092 |
| handshape error | 0.514 | 1.304 |

Highest wrist point (y, shoulder widths): source 0.389, avatar 0.463, difference 0.074.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.114 | 0.203 |
| wrist height error signed | 0.1 | 0.154 |
| wrist sideways error signed | -0.04 | 0.003 |
| wrist height vs nose error signed | 0.076 | 0.151 |
| elbow height error | 0.081 | 0.184 |
| handshape error | 0.286 | 1.226 |

Highest wrist point (y, shoulder widths): source 0.047, avatar 0.146, difference 0.099.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
