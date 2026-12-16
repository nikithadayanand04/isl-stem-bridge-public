# Visual loop check: oxygen_sign_2

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.273 | ≤ 0.15 | FAIL |
| left wrist error p90 | 0.317 | ≤ 0.3 | FAIL |
| left elbow height error median | 0.037 | ≤ 0.2 | pass |
| left peak height error | 0.142 | ≤ 0.2 | pass |
| left handshape error median | 0.464 | ≤ 0.3 | FAIL |
| right wrist error median | 0.095 | ≤ 0.15 | pass |
| right wrist error p90 | 0.236 | ≤ 0.3 | pass |
| right elbow height error median | 0.031 | ≤ 0.2 | pass |
| right peak height error | 0.051 | ≤ 0.2 | pass |
| right handshape error median | 0.189 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.273 | 0.317 |
| wrist height error signed | 0.272 | 0.317 |
| wrist sideways error signed | 0.033 | 0.06 |
| wrist height vs nose error signed | 0.347 | 0.406 |
| elbow height error | 0.037 | 0.058 |
| handshape error | 0.464 | 0.545 |

Highest wrist point (y, shoulder widths): source 0.738, avatar 0.881, difference 0.142.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.095 | 0.236 |
| wrist height error signed | -0.014 | 0.234 |
| wrist sideways error signed | -0.078 | 0.041 |
| wrist height vs nose error signed | 0.093 | 0.304 |
| elbow height error | 0.031 | 0.047 |
| handshape error | 0.189 | 0.64 |

Highest wrist point (y, shoulder widths): source -0.201, avatar -0.251, difference 0.051.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
