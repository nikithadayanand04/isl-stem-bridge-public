# Visual loop check: carbon_dioxide_sign_2

The avatar was rendered framed like the source video and tracked with the same tracker. Each frame is
centred on the shoulder midpoint and measured in shoulder widths (y down: + means lower in the picture).
Nothing here uses the retargeting's own scaling.

## Result: FAIL

| Check | Value | Limit | Result |
| --- | --- | --- | --- |
| left wrist error median | 0.259 | ≤ 0.15 | FAIL |
| left wrist error p90 | 0.336 | ≤ 0.3 | FAIL |
| left elbow height error median | 0.038 | ≤ 0.2 | pass |
| left peak height error | 0.236 | ≤ 0.2 | FAIL |
| left handshape error median | 0.58 | ≤ 0.3 | FAIL |
| right wrist error median | 0.148 | ≤ 0.15 | pass |
| right wrist error p90 | 0.426 | ≤ 0.3 | FAIL |
| right elbow height error median | 0.016 | ≤ 0.2 | pass |
| right peak height error | 0.011 | ≤ 0.2 | pass |
| right handshape error median | 0.469 | ≤ 0.3 | FAIL |

## Left hand (signer's left)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.259 | 0.336 |
| wrist height error signed | 0.253 | 0.335 |
| wrist sideways error signed | 0.048 | 0.071 |
| wrist height vs nose error signed | 0.297 | 0.411 |
| elbow height error | 0.038 | 0.072 |
| handshape error | 0.58 | 1.446 |

Highest wrist point (y, shoulder widths): source 0.646, avatar 0.883, difference 0.236.

## Right hand (signer's right)

| Measure | Median | p90 |
| --- | --- | --- |
| wrist error | 0.148 | 0.426 |
| wrist height error signed | 0.143 | 0.424 |
| wrist sideways error signed | -0.007 | 0.036 |
| wrist height vs nose error signed | 0.197 | 0.437 |
| elbow height error | 0.016 | 0.066 |
| handshape error | 0.469 | 0.876 |

Highest wrist point (y, shoulder widths): source -0.256, avatar -0.267, difference 0.011.

Video: `side_by_side.mp4` (source | avatar render | both skeletons, blue = source, red = avatar).
