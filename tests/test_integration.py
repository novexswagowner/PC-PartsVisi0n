from io import BytesIO
from pathlib import Path

import mlflow
import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image
from torchvision import transforms

from main import app


@pytest.mark.integration
def test_predict_with_registry_model():
    image_path = Path(__file__).resolve().parents[1] / "data/raw/pc_parts/gpu/1.jpg"
    image_bytes = image_path.read_bytes()

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        model_version = health.json()["version"]

        response = client.post(
            "/predict", files={"file": (image_path.name, image_bytes, "image/jpeg")}
        )
        assert response.status_code == 200
        result = response.json()

        model_uri = f"models:/PCPartsVision/{model_version}"
        model = mlflow.pytorch.load_model(model_uri, map_location="cpu")
        model.eval()
        metadata = mlflow.models.get_model_info(model_uri).metadata

        transform = transforms.Compose([
            transforms.Resize(metadata["resize_size"]),
            transforms.CenterCrop(metadata["image_size"]),
            transforms.ToTensor(),
            transforms.Normalize(metadata["mean"], metadata["std"]),
        ])
        with Image.open(BytesIO(image_bytes)) as image:
            tensor = transform(image.convert("RGB")).unsqueeze(0)

        with torch.inference_mode():
            probabilities = torch.softmax(model(tensor), dim=1)
            confidence, index = probabilities.max(dim=1)

        assert result["label"] == metadata["classes"][index.item()]
        assert result["confidence"] == pytest.approx(confidence.item(), abs=1e-6)
        assert result["model_version"] == model_version
        assert result["label"] in health.json()["classes"]
        assert 0 <= result["confidence"] <= 1
