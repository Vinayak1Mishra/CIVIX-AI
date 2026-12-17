"""
Export the trained models to ONNX so the app can run without PyTorch / XGBoost.

Run this only after re-training. Needs:  pip install -r backend/requirements-ml.txt

  ai_engine/trained_models/yolov8_garbage.pt  -> yolov8_garbage.onnx
  ai_engine/trained_models/yolov8n.pt         -> yolov8n.onnx
  ai_engine/forecasting/saved_model/*.joblib  -> forecast_model.onnx + forecast_meta.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
MODELS = ROOT / "ai_engine" / "trained_models"
FORECAST = ROOT / "ai_engine" / "forecasting" / "saved_model"


def export_yolo():
    import onnx
    import torch
    from ultralytics import YOLO

    class WithEmbedding(torch.nn.Module):
        """YOLO predictions plus the pooled backbone feature (used for duplicate photo matching)."""

        def __init__(self, net):
            super().__init__()
            self.net = net

        def forward(self, x):
            store = {}
            hook = self.net.model[9].register_forward_hook(lambda m, i, o: store.__setitem__("feat", o))
            y = self.net(x)
            hook.remove()
            y = y[0] if isinstance(y, (tuple, list)) else y
            return y, store["feat"].mean((2, 3))

    for name in ("yolov8_garbage", "yolov8n"):
        yolo = YOLO(str(MODELS / f"{name}.pt"))
        net = yolo.model.float().fuse().eval()
        for m in net.modules():
            if hasattr(m, "export"):
                m.export, m.format = True, "onnx"
            if hasattr(m, "dynamic"):
                m.dynamic = True
        out = MODELS / f"{name}.onnx"
        wrapped = WithEmbedding(net)
        dummy = torch.zeros(1, 3, 640, 640)
        wrapped(dummy)
        torch.onnx.export(
            wrapped, dummy, str(out), opset_version=17,
            input_names=["images"], output_names=["preds", "embedding"],
            dynamic_axes={"images": {2: "h", 3: "w"}, "preds": {2: "n"}}, dynamo=False,
        )
        graph = onnx.load(str(out))
        graph.ir_version = 9
        meta = graph.metadata_props.add()
        meta.key, meta.value = "names", json.dumps({int(k): v for k, v in yolo.names.items()})
        # The size the network was trained at; running at another size changes its answers
        meta = graph.metadata_props.add()
        meta.key, meta.value = "imgsz", str(int(yolo.overrides.get("imgsz", 640)))
        onnx.save(graph, str(out))
        print(f"exported {out.name} (image size {meta.value})")


def export_forecast():
    import joblib
    import numpy as np
    import onnx
    from onnxmltools import convert_xgboost
    from onnxmltools.convert.common.data_types import FloatTensorType
    from sklearn.metrics import mean_absolute_error, mean_squared_error

    from ai_engine.forecasting.feature_engineering import build_forecasting_features
    from ai_engine.forecasting.generate_dataset import prepare_daily_series
    from ai_engine.forecasting.preprocess import chronological_split
    from ai_engine.forecasting.train import FEATURE_COLS

    model = joblib.load(FORECAST / "forecast_model.joblib")
    encoder = joblib.load(FORECAST / "area_encoder.joblib")

    daily = prepare_daily_series()
    feats = build_forecasting_features(daily)
    feats["area_enc"] = encoder.transform(feats[["area_name"]])
    _, _, test = chronological_split(feats)
    pred = model.predict(test[FEATURE_COLS].to_numpy(dtype="float32"))
    residual = test["complaint_count"].to_numpy() - pred
    meta = {
        "areas": [str(a) for a in encoder.categories_[0]],
        "features": FEATURE_COLS,
        "test_rows": int(len(test)),
        "mae": round(float(mean_absolute_error(test["complaint_count"], pred)), 2),
        "rmse": round(float(np.sqrt(mean_squared_error(test["complaint_count"], pred))), 2),
        "baseline_mae": round(float(mean_absolute_error(test["complaint_count"], test["lag_7"])), 2),
        # 80% prediction interval taken from the errors the model made on unseen test days
        "residual_p10": round(float(np.quantile(residual, 0.10)), 3),
        "residual_p90": round(float(np.quantile(residual, 0.90)), 3),
        "history_records": int(daily["complaint_count"].sum()),
        "history_start": str(daily["date"].min().date()),
        "history_end": str(daily["date"].max().date()),
    }
    booster = model.get_booster()
    booster.feature_names = [f"f{i}" for i in range(len(FEATURE_COLS))]
    onx = convert_xgboost(model, initial_types=[("X", FloatTensorType([None, len(FEATURE_COLS)]))], target_opset=15)
    onx.ir_version = 9
    onnx.save(onx, str(FORECAST / "forecast_model.onnx"))

    import onnxruntime as ort
    sess = ort.InferenceSession(str(FORECAST / "forecast_model.onnx"), providers=["CPUExecutionProvider"])
    again = sess.run(None, {"X": test[FEATURE_COLS].to_numpy(dtype="float32")})[0].ravel()
    print("largest ONNX vs XGBoost difference:", float(np.abs(again - pred).max()))
    (FORECAST / "forecast_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "yolo"):
        export_yolo()
    if which in ("all", "forecast"):
        export_forecast()
