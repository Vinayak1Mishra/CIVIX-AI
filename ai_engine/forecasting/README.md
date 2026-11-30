# Complaint Volume & Collection Demand Forecasting

## Overview
Predicts daily municipal garbage complaint surges and collection resource demand for the next 7 days across municipal wards.

## Model Architecture
- **Algorithm**: XGBoost Regressor (with Random Forest fallback)
- **Features**: Lagged complaints ($t-1, t-2, t-7, t-14$), rolling 7-day mean/std, cyclical calendar sinusoids, area embeddings, weekend indicator.
- **Evaluation Metrics**: MAE, RMSE, and $R^2$ evaluated on time-ordered validation and test partitions.
- **Leakage Prevention**: Strictly zero forward target leakage; features are shifted prior to rolling aggregations.

## Training
```bash
python train.py
```
Outputs model weights to `ai_engine/forecasting/saved_model/forecast_model.joblib`.
