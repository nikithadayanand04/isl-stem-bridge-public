# Visual loop check: photosynthesis

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.141 | ≤ 0.15 | pass |
| left wrist error p90 | 0.185 | ≤ 0.3 | pass |
| left elbow height error median | 0.044 | ≤ 0.2 | pass |
| left peak height error | 0.142 | ≤ 0.2 | pass |
| left handshape error median | 0.577 | ≤ 0.3 | FAIL |
| right wrist error median | 0.089 | ≤ 0.15 | pass |
| right wrist error p90 | 0.192 | ≤ 0.3 | pass |
| right elbow height error median | 0.042 | ≤ 0.2 | pass |
| right peak height error | 0.072 | ≤ 0.2 | pass |
| right handshape error median | 0.231 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.141 | 0.185 |
| wrist height error signed | 0.111 | 0.161 |
| wrist sideways error signed | 0.072 | 0.128 |
| wrist height vs nose error signed | 0.165 | 0.23 |
| elbow height error | 0.044 | 0.096 |
| handshape error | 0.577 | 1.65 |

Highest wrist point (y, shoulder widths): source -0.243, avatar -0.101, difference 0.142.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.089 | 0.192 |
| wrist height error signed | 0.049 | 0.11 |
| wrist sideways error signed | 0.031 | 0.16 |
| wrist height vs nose error signed | 0.108 | 0.189 |
| elbow height error | 0.042 | 0.113 |
| handshape error | 0.231 | 0.596 |

Highest wrist point (y, shoulder widths): source -0.711, avatar -0.783, difference 0.072.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
