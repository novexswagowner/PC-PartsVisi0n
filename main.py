import os
from contextlib import asynccontextmanager

import mlflow
import mlflow.pytorch
from fastapi import FastAPI, HTTPException, Request, UploadFile
from mlflow import MlflowClient
from PIL import Image, UnidentifiedImageError

from inference import build_transform, predict


@asynccontextmanager
async def lifespan(app: FastAPI):
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    mlflow.set_tracking_uri(tracking_uri)

    client = MlflowClient()
    model_version = client.get_model_version_by_alias("PCPartsVision", "champion")
    model_uri = f"models:/PCPartsVision/{model_version.version}"

    model = mlflow.pytorch.load_model(model_uri, map_location="cpu")
    model.eval()
    metadata = mlflow.models.get_model_info(model_uri).metadata

    app.state.model = model
    app.state.metadata = metadata
    app.state.transform = build_transform(metadata)
    app.state.model_version = model_version.version
    print(f"Loaded PCPartsVision v{model_version.version}")

    yield

    del app.state.model


app = FastAPI(title="PC Parts Vision", lifespan=lifespan)


@app.get("/health")
def health(request: Request):
    return {
        "status": "ok",
        "model": "PCPartsVision",
        "version": request.app.state.model_version,
        "classes": request.app.state.metadata["classes"],
    }


@app.post("/predict")
def predict_image(file: UploadFile, request: Request):
    try:
        with Image.open(file.file) as image:
            image.load()
            image = image.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(status_code=400, detail="Invalid image file")

    state = request.app.state
    result = predict(state.model, image, state.transform, state.metadata["classes"])
    return {**result, "model_version": state.model_version}
