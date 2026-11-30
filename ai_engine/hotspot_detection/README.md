# Recurring Hotspot Detection Module

## Overview
Identifies high-density, persistent illegal waste dumping points using DBSCAN spatial density clustering on spherical coordinates (Haversine metric).

## Parameters
- **$\epsilon$ (Epsilon)**: 200 meters (converted to radians on Earth sphere).
- **min_samples**: 3 complaints.
- **Risk Score Formulation**:
  $$\text{Risk Score} = \min(10.0, 0.35 \cdot N + 0.40 \cdot f_{\text{week}} + 0.8 \cdot \bar{S})$$
