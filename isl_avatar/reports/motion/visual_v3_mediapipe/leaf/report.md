# Visual loop check: leaf

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.136 | ≤ 0.15 | pass |
| left wrist error p90 | 0.148 | ≤ 0.3 | pass |
| left elbow height error median | 0.046 | ≤ 0.2 | pass |
| left peak height error | 0.084 | ≤ 0.2 | pass |
| right wrist error median | 0.073 | ≤ 0.15 | pass |
| right wrist error p90 | 0.119 | ≤ 0.3 | pass |
| right elbow height error median | 0.039 | ≤ 0.2 | pass |
| right peak height error | 0.056 | ≤ 0.2 | pass |
| right handshape error median | 0.315 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.136 | 0.148 |
| wrist height error signed | -0.082 | -0.048 |
| wrist sideways error signed | -0.08 | 0.014 |
| wrist height vs nose error signed | -0.078 | -0.052 |
| elbow height error | 0.046 | 0.069 |

Highest wrist point (y, shoulder widths): source 1.525, avatar 1.442, difference 0.084.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.073 | 0.119 |
| wrist height error signed | 0.058 | 0.102 |
| wrist sideways error signed | -0.013 | 0.027 |
| wrist height vs nose error signed | 0.065 | 0.092 |
| elbow height error | 0.039 | 0.124 |
| handshape error | 0.315 | 0.524 |

Highest wrist point (y, shoulder widths): source -0.14, avatar -0.084, difference 0.056.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
