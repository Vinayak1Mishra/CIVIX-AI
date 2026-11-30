# Duplicate Complaint Detection Module

## Overview
Detects redundant or duplicate citizen reports for the same garbage dumping incident without silently discarding submissions. Reports are grouped into parent incidents while preserving citizen attribution.

## Pipeline
1. Generate a high-dimensional feature embedding for the uploaded image using MobileNetV3.
2. Query active complaints within a 500-meter radius submitted within the last 72 hours.
3. Compute cosine similarity between image embeddings.
4. Calculate Haversine geographic distance in meters.
5. Compute a multi-factor duplicate probability score:
   $$\text{Probability} = 0.50 \cdot S_{\text{visual}} + 0.30 \cdot S_{\text{spatial}} + 0.20 \cdot S_{\text{temporal}}$$
6. Flag matches exceeding the 0.40 probability threshold for administrative review.
