import torch
from PIL import Image
from torchvision import transforms


def build_transform(metadata):
    return transforms.Compose([
        transforms.Resize(metadata["resize_size"]),
        transforms.CenterCrop(metadata["image_size"]),
        transforms.ToTensor(),
        transforms.Normalize(metadata["mean"], metadata["std"]),
    ])


def predict(model, image: Image.Image, transform, classes):
    tensor = transform(image.convert("RGB")).unsqueeze(0)

    with torch.inference_mode():
        logits = model(tensor)
        probabilities = torch.softmax(logits, dim=1)
        confidence, index = probabilities.max(dim=1)

    return {
        "label": classes[index.item()],
        "confidence": confidence.item(),
    }
