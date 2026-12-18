"""
Halves the size of the YOLO .onnx files by storing their weights as 16-bit numbers.

The network still calculates with 32-bit numbers: ONNX Runtime converts the weights back when it
loads the file. Run after scripts/export_onnx.py. Needs:  pip install onnx==1.18.0
"""
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

MODELS = Path(__file__).resolve().parent.parent / "ai_engine" / "trained_models"


def shrink(path: Path):
    model = onnx.load(str(path))
    graph, casts = model.graph, []
    for tensor in graph.initializer:
        if tensor.data_type != TensorProto.FLOAT:
            continue
        values = numpy_helper.to_array(tensor)
        if values.size < 1000 or np.abs(values).max() > 60000:
            continue
        name, small = tensor.name, tensor.name + "_16bit"
        tensor.CopyFrom(numpy_helper.from_array(values.astype(np.float16), small))
        casts.append(helper.make_node("Cast", [small], [name], to=TensorProto.FLOAT, name=f"restore_{name}"))
    if not casts:
        print(f"{path.name} is already small")
        return
    nodes = casts + list(graph.node)
    del graph.node[:]
    graph.node.extend(nodes)
    onnx.checker.check_model(model)
    before = path.stat().st_size
    onnx.save(model, str(path))
    print(f"{path.name}: {before / 1e6:.1f} MB -> {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    for file in ("yolov8_garbage.onnx", "yolov8n.onnx"):
        shrink(MODELS / file)
