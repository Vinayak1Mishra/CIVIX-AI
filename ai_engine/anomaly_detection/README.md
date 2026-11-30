# Complaint Spike and Anomaly Detection Module

## Overview
Detects sudden, localized surges in waste complaints indicative of large-scale illegal dumping events, festival litter surges, or collection service failures.

## Methodology
- Tracks daily complaint counts per area across rolling baseline windows (14 days).
- Computes empirical mean ($\mu$) and standard deviation ($\sigma$).
- Evaluates recent activity using z-score:
  $$z = \frac{\bar{x}_{\text{recent}} - \mu}{\sigma}$$
- Triggers alert when $z \ge 2.2$ and recent volume exceeds $1.5 \times$ baseline.
