# Visual loop check: photosynthesis

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.142 | ≤ 0.15 | pass |
| left wrist error p90 | 0.18 | ≤ 0.3 | pass |
| left elbow height error median | 0.045 | ≤ 0.2 | pass |
| left peak height error | 0.144 | ≤ 0.2 | pass |
| left handshape error median | 0.568 | ≤ 0.3 | FAIL |
| right wrist error median | 0.09 | ≤ 0.15 | pass |
| right wrist error p90 | 0.193 | ≤ 0.3 | pass |
| right elbow height error median | 0.043 | ≤ 0.2 | pass |
| right peak height error | 0.071 | ≤ 0.2 | pass |
| right handshape error median | 0.215 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.142 | 0.18 |
| wrist height error signed | 0.11 | 0.157 |
| wrist sideways error signed | 0.065 | 0.13 |
| wrist height vs nose error signed | 0.164 | 0.23 |
| elbow height error | 0.045 | 0.095 |
| handshape error | 0.568 | 1.395 |

Highest wrist point (y, shoulder widths): source -0.243, avatar -0.099, difference 0.144.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.09 | 0.193 |
| wrist height error signed | 0.051 | 0.111 |
| wrist sideways error signed | 0.032 | 0.161 |
| wrist height vs nose error signed | 0.109 | 0.189 |
| elbow height error | 0.043 | 0.107 |
| handshape error | 0.215 | 0.576 |

Highest wrist point (y, shoulder widths): source -0.711, avatar -0.782, difference 0.071.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
