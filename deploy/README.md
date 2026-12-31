# Деплой PC Parts Vision на VPS

## 1. Подготовка сервера

Понадобится Linux VPS (x86-64), Docker Engine и Docker Compose. MLflow и PostgreSQL работают с постоянными volumes. API запускается из образа GHCR.

```bash
git clone https://github.com/novexswagowner/PC-PartsVisi-n.git
cd PC-PartsVisi-n
umask 077
cp .env.vps.example .env.vps
```

Сгенерируйте пароль командой `openssl rand -hex 24` и запишите его в `POSTGRES_PASSWORD` файла `.env.vps`. Hex-пароль безопасно включается в URI PostgreSQL без URL-кодирования. При необходимости укажите конкретный тег образа `sha-<commit>` в `API_IMAGE`.

Если пакет GHCR приватный, авторизуйтесь через `docker login ghcr.io` с GitHub username и personal access token (classic) с правом `read:packages`. Для публичного пакета достаточно обычного pull.

```bash
docker compose --env-file .env.vps -f compose.vps.yaml config --quiet
docker compose --env-file .env.vps -f compose.vps.yaml pull api
```

## 2. Резервная копия MLflow на Windows

Запустите из корня проекта в PowerShell 7:

```powershell
pwsh -NoProfile -File deploy/backup-mlflow.ps1
```

Скрипт на время приостанавливает API и MLflow, сохраняет логический дамп PostgreSQL и архив всего тома артефактов, вычисляет SHA-256 и восстанавливает работу исходных сервисов. Файлы лежат в `backups/<timestamp>/` и исключены из Git.

## 3. Перенос на VPS

Пример с PowerShell из корня проекта. Подставьте имя реально созданной копии и адрес VPS.

```powershell
scp -r backups/<timestamp> user@VPS:~/
```

На VPS, в корне клонированного проекта:

```bash
bash deploy/restore-mlflow.sh "$HOME/<timestamp>"
```

Скрипт проверяет контрольные суммы и пустоту целевой БД и тома артефактов, восстанавливает архивы и запускает сервисы. Восстановление рассчитано на новую установку. Существующая БД с таблицами или непустой том артефактов приводят к остановке скрипта. Если восстановление прервалось, для новой попытки используйте новый Compose-проект с отдельными volumes.

## 4. Проверка

На VPS:

```bash
docker compose --env-file .env.vps -f compose.vps.yaml ps
curl -f http://127.0.0.1:8001/health
```

Ожидается версия `1`, модель `PCPartsVision` и список из 14 классов. Можно отправить отдельную фотографию через `curl -F 'file=@image.jpg' http://127.0.0.1:8001/predict`.

Для доступа к MLflow UI и Swagger с компьютера используйте SSH-туннель (если локальные порты 5000/8001 заняты, выберите другие):

```bash
ssh -N -L 15000:127.0.0.1:5000 -L 18001:127.0.0.1:8001 user@VPS
```

MLflow UI: http://127.0.0.1:15000 ; Swagger: http://127.0.0.1:18001/docs. PostgreSQL доступен только в сети Docker. Публичный HTTPS-доступ к API можно отдельно настроить через reverse proxy с доменом; MLflow оставляем в приватном доступе.

## 5. Обновление API

```bash
docker compose --env-file .env.vps -f compose.vps.yaml pull api
docker compose --env-file .env.vps -f compose.vps.yaml up -d --no-deps api
```

Новый контейнер при старте загружает версию модели, на которую указывает alias `champion`. Для отката приложения укажите предыдущий `sha-<commit>` в `API_IMAGE` и повторите команды. Для обновления модели можно назначить alias новой версии и перезапустить API.
