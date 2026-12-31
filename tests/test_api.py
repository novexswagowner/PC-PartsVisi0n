from io import BytesIO
from types import SimpleNamespace

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image

import main


class FakeModel(torch.nn.Module):
    def forward(self, images):
        assert images.shape == (1, 3, 224, 224)
        return torch.tensor([[0.0, 3.0]])


@pytest.fixture
def client(monkeypatch):
    metadata = {
        "classes": ["cpu", "gpu"],
        "resize_size": 256,
        "image_size": 224,
        "mean": [0.485, 0.456, 0.406],
        "std": [0.229, 0.224, 0.225],
    }
    registry_client = SimpleNamespace(
        get_model_version_by_alias=lambda name, alias: SimpleNamespace(version="1")
    )

    monkeypatch.setattr(main, "MlflowClient", lambda: registry_client)
    monkeypatch.setattr(main.mlflow, "set_tracking_uri", lambda uri: None)
    monkeypatch.setattr(main.mlflow.pytorch, "load_model", lambda *args, **kwargs: FakeModel())
    monkeypatch.setattr(main.mlflow.models, "get_model_info", lambda uri: SimpleNamespace(metadata=metadata))

    with TestClient(main.app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["version"] == "1"


def test_predict_image(client):
    buffer = BytesIO()
    Image.new("RGB", (256, 256)).save(buffer, format="JPEG")

    response = client.post("/predict", files={"file": ("image.jpg", buffer.getvalue(), "image/jpeg")})

    assert response.status_code == 200
    result = response.json()
    assert result["label"] == "gpu"
    assert result["confidence"] == pytest.approx(0.952574)
    assert result["model_version"] == "1"


def test_invalid_image(client):
    response = client.post("/predict", files={"file": ("bad.jpg", b"invalid data", "image/jpeg")})

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid image file"


def test_missing_file(client):
    response = client.post("/predict")

    assert response.status_code == 422
