# Guía de Compilación, Firma y Despliegue — GlobalValue

## 1. Compilación multiplataforma (5 targets Flutter)

```bash
cd apps/mobile
flutter build appbundle --release                 # Android (AAB)
flutter build apk --release                       # Android (APK)
flutter build ipa --release                       # iOS (IPA)
flutter build macos --release                     # macOS Desktop
flutter build windows --release                   # Windows Desktop
flutter build web --release                       # Web / PWA
```

## 2. Despliegue PWA a Firebase Hosting

```bash
cd apps/mobile
flutter build web --release
firebase deploy --only hosting --config ../../infra/firebase/firebase.json
```

## 3. Firma, notarización y auto-update de escritorio con Conveyor

```bash
cd infra/conveyor
conveyor make windows-package   # MSIX firmado + WinSparkle
conveyor make macos-package     # DMG firmado + notarizado Apple + Sparkle appcast
conveyor make linux-package     # Paquete Linux (opcional)
```

## 4. Despliegue del BFF FastAPI en Cloud Run

```bash
docker build -f infra/docker/Dockerfile.bff -t gcr.io/PROJECT/globalvalue-bff .
gcloud run deploy globalvalue-bff \
  --image gcr.io/PROJECT/globalvalue-bff \
  --region europe-west1 \
  --set-env-vars EULERPOOL_KEY=...,ALPHAVANTAGE_KEY=...,FMP_KEY=...,FRED_KEY=...,RENTCAST_KEY=...,HF_API_TOKEN=...
```

## 5. Cron Jobs en Cloud Scheduler (Módulo H)

```bash
gcloud scheduler jobs create http globalvalue-daily-sync \
  --schedule="0 2 * * *" --uri="https://BFF_URL/api/v1/cron/daily_sync"

gcloud scheduler jobs create http globalvalue-buffett-scores \
  --schedule="0 3 * * *" --uri="https://BFF_URL/api/v1/cron/recalculate_buffett_scores"

gcloud scheduler jobs create http globalvalue-predictions \
  --schedule="0 4 * * *" --uri="https://BFF_URL/api/v1/cron/regenerate_predictions"

gcloud scheduler jobs create http globalvalue-news-horizon \
  --schedule="*/15 * * * *" --uri="https://BFF_URL/api/v1/cron/poll_news_and_horizon"

gcloud scheduler jobs create http globalvalue-calendar-biquote \
  --schedule="0 */6 * * *" --uri="https://BFF_URL/api/v1/cron/sync_economic_calendar"

gcloud scheduler jobs create http globalvalue-weekly-backtest \
  --schedule="0 5 * * 0" --uri="https://BFF_URL/api/v1/cron/weekly_backtest_calibration"
```
