# AI Cleanup Verification Module

## Overview
Evaluates before-and-after photographs submitted by municipal workers to verify whether garbage has been adequately cleared prior to administrative sign-off and map marker status change (Orange -> Green).

## Improvement Formula
$$\text{Cleanup Improvement (\%)} = \left(\frac{\text{Before Garbage Area} - \text{After Garbage Area}}{\text{Before Garbage Area}}\right) \times 100$$

## Outcomes
- **PASSED**: $\ge 70\%$ improvement with residual coverage $\le 15\%$.
- **FAILED**: $< 35\%$ improvement or residual coverage $> 35\%$.
- **MANUAL REVIEW**: Borderline cases requiring administrative decision.
