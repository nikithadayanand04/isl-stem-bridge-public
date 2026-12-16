# Visual loop check: breathe

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: PASS

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.062 | ≤ 0.15 | pass |
| left wrist error p90 | 0.12 | ≤ 0.3 | pass |
| left elbow height error median | 0.021 | ≤ 0.2 | pass |
| left peak height error | 0.008 | ≤ 0.2 | pass |
| right wrist error median | 0.102 | ≤ 0.15 | pass |
| right wrist error p90 | 0.209 | ≤ 0.3 | pass |
| right elbow height error median | 0.023 | ≤ 0.2 | pass |
| right peak height error | 0.072 | ≤ 0.2 | pass |
| right handshape error median | 0.288 | ≤ 0.3 | pass |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.062 | 0.12 |
| wrist height error signed | -0.021 | 0.061 |
| wrist sideways error signed | 0.025 | 0.112 |
| wrist height vs nose error signed | -0.031 | 0.025 |
| elbow height error | 0.021 | 0.054 |

Highest wrist point (y, shoulder widths): source 1.432, avatar 1.44, difference 0.008.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.102 | 0.209 |
| wrist height error signed | 0.086 | 0.189 |
| wrist sideways error signed | -0.022 | 0.028 |
| wrist height vs nose error signed | 0.077 | 0.19 |
| elbow height error | 0.023 | 0.08 |
| handshape error | 0.288 | 0.558 |

Highest wrist point (y, shoulder widths): source -0.197, avatar -0.125, difference 0.072.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
