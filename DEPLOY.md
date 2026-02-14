# Deploying to GCP Cloud Run

## Prerequisites

- `gcloud` CLI installed and authenticated
- A GCP project with billing enabled
- A Telegram bot token from [@BotFather](https://t.me/BotFather)

## 1. Create a GCS Bucket for DB Persistence

```bash
export PROJECT_ID=your-gcp-project
export REGION=europe-west1
export BUCKET_NAME=${PROJECT_ID}-spend-tracker-db

gcloud storage buckets create gs://${BUCKET_NAME} \
  --project=${PROJECT_ID} \
  --location=${REGION}
```

## 2. Build and Push the Container

```bash
export IMAGE=gcr.io/${PROJECT_ID}/spend-tracker-bot

gcloud builds submit --tag ${IMAGE}
```

## 3. Deploy to Cloud Run

```bash
gcloud run deploy spend-tracker-bot \
  --image ${IMAGE} \
  --region ${REGION} \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars="BOT_TOKEN=your-bot-token" \
  --set-env-vars="ALLOWED_USER_IDS=123456789" \
  --set-env-vars="GCS_BUCKET=${BUCKET_NAME}" \
  --set-env-vars="DEFAULT_CURRENCY=EUR" \
  --set-env-vars="WEBHOOK_SECRET=$(openssl rand -hex 32)" \
  --min-instances=0 \
  --max-instances=1
```

## 4. Set the Webhook URL

After deploy, get the service URL:

```bash
SERVICE_URL=$(gcloud run services describe spend-tracker-bot \
  --region ${REGION} --format 'value(status.url)')
```

Update the service with the webhook URL:

```bash
gcloud run services update spend-tracker-bot \
  --region ${REGION} \
  --set-env-vars="WEBHOOK_URL=${SERVICE_URL}/webhook"
```

## 5. Verify

Send a message to your bot in Telegram. Check Cloud Run logs:

```bash
gcloud run services logs read spend-tracker-bot --region ${REGION} --limit 20
```
