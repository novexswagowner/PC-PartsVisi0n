# PC Parts Vision
CV проект для классификации пк комплектующих и периферии по фотографиям 

Охватывает полный мл цикл: от исследования данных до авто доставки приложения

## Tech Stack
- ML/DL: scikit-learn, PyTorch, torchvision, ResNet18, HOG
- Data Analysis: Pandas, NumPy, Matplotlib, Seaborn
- MLOps: MLflow, Model Registry, PostgreSQL
- Backend: FastAPI, Uvicorn
- Infrastructure: Docker, Docker Compose
- CI/CD: GitHub Actions, GitHub Container Registry
- Testing: pytest
## Dataset

[PC Parts Images Dataset](https://www.kaggle.com/datasets/asaniczka/pc-parts-images-dataset-classification)

- 3279 исходных изображений
- 2992 изображения после очистки
- 14 классов
- Train/validation/test — 70/15/15

## Results

|Model|Test Accuracy|Test Macro F1|
|---|--:|--:|
|HOG + SVM|40.98%|37.32%|
|ResNet18 Feature Extraction|76.17%|75.92%|
|**ResNet18 Fine-tuning**|**77.95%**|**77.82%**|


## API

- `GET /health` - service health check
- `POST /predict` - image classification
- `GET /docs` - Swagger UI

## CI/CD

GitHub Actions автоматически собирает Docker-образ, запускает тесты и публикует проверенный образ в GHCR

Удалённый деплой запланирован, текущий запуск Docker Compose использует предварительно заполненный локальный MLflow Registry
