# Cloud Run Deployment Guide

This guide explains how to deploy the DrugSense backend to Google Cloud Run.

## Prerequisites

1. Google Cloud SDK installed (`gcloud` CLI)
2. Docker installed locally (for testing)
3. A Google Cloud project with billing enabled
4. Cloud Run API enabled in your project

## Environment Variables

The following environment variables need to be configured in Cloud Run:

- `LITELLM_BASE_URL` - LiteLLM API base URL
- `LITELLM_MASTER_KEY` - LiteLLM API key
- `LANGSMITH_API_KEY` - LangSmith API key
- `LANGSMITH_TRACING` - Enable LangSmith tracing (true/false)
- `LANGSMITH_PROJECT` - LangSmith project name
- `PHOENIX_HTTP_ENDPOINT` - Phoenix AI endpoint
- `PHOENIX_PROJECT_NAME` - Phoenix project name

## Local Testing

Test the Docker image locally before deploying:

```bash
# Build the image
docker build -t drugsense-backend .

# Run locally with environment variables
docker run -p 8080:8080 \
  -e LITELLM_BASE_URL="your-url" \
  -e LITELLM_MASTER_KEY="your-key" \
  -e LANGSMITH_API_KEY="your-key" \
  -e LANGSMITH_TRACING="true" \
  -e LANGSMITH_PROJECT="drugsense-dupixent" \
  -e PHOENIX_HTTP_ENDPOINT="your-endpoint" \
  -e PHOENIX_PROJECT_NAME="dupixent-drugsense" \
  drugsense-backend

# Test the health endpoint
curl http://localhost:8080/health
```

## Deployment to Cloud Run

### Option 1: Deploy from Source (Recommended)

Cloud Run can build the Docker image for you:

```bash
# Set your project ID
export PROJECT_ID="your-gcp-project-id"
export REGION="us-central1"  # or your preferred region
export SERVICE_NAME="drugsense-backend"

# Deploy to Cloud Run
gcloud run deploy $SERVICE_NAME \
  --source . \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "LITELLM_BASE_URL=https://litellm-dev.icliniq.com/" \
  --set-env-vars "LITELLM_MASTER_KEY=your-key" \
  --set-env-vars "LANGSMITH_API_KEY=your-key" \
  --set-env-vars "LANGSMITH_TRACING=true" \
  --set-env-vars "LANGSMITH_PROJECT=drugsense-dupixent" \
  --set-env-vars "PHOENIX_HTTP_ENDPOINT=https://phoenix-ai-dev.icliniq.com/v1/traces" \
  --set-env-vars "PHOENIX_PROJECT_NAME=dupixent-drugsense" \
  --memory 1Gi \
  --cpu 1 \
  --timeout 300 \
  --max-instances 10 \
  --min-instances 0
```

### Option 2: Deploy from Container Registry

Build and push to Google Container Registry first:

```bash
# Set variables
export PROJECT_ID="your-gcp-project-id"
export REGION="us-central1"
export SERVICE_NAME="drugsense-backend"
export IMAGE_NAME="gcr.io/$PROJECT_ID/$SERVICE_NAME"

# Configure Docker to use gcloud as credential helper
gcloud auth configure-docker

# Build and tag the image
docker build -t $IMAGE_NAME .

# Push to Container Registry
docker push $IMAGE_NAME

# Deploy to Cloud Run
gcloud run deploy $SERVICE_NAME \
  --image $IMAGE_NAME \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "LITELLM_BASE_URL=https://litellm-dev.icliniq.com/" \
  --set-env-vars "LITELLM_MASTER_KEY=your-key" \
  --set-env-vars "LANGSMITH_API_KEY=your-key" \
  --set-env-vars "LANGSMITH_TRACING=true" \
  --set-env-vars "LANGSMITH_PROJECT=drugsense-dupixent" \
  --set-env-vars "PHOENIX_HTTP_ENDPOINT=https://phoenix-ai-dev.icliniq.com/v1/traces" \
  --set-env-vars "PHOENIX_PROJECT_NAME=dupixent-drugsense" \
  --memory 1Gi \
  --cpu 1 \
  --timeout 300 \
  --max-instances 10 \
  --min-instances 0
```

### Option 3: Using Secret Manager (Recommended for Production)

For better security, store sensitive values in Secret Manager:

```bash
# Create secrets
echo -n "your-litellm-key" | gcloud secrets create litellm-master-key --data-file=-
echo -n "your-langsmith-key" | gcloud secrets create langsmith-api-key --data-file=-

# Deploy with secrets
gcloud run deploy $SERVICE_NAME \
  --source . \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "LITELLM_BASE_URL=https://litellm-dev.icliniq.com/" \
  --set-env-vars "LANGSMITH_TRACING=true" \
  --set-env-vars "LANGSMITH_PROJECT=drugsense-dupixent" \
  --set-env-vars "PHOENIX_HTTP_ENDPOINT=https://phoenix-ai-dev.icliniq.com/v1/traces" \
  --set-env-vars "PHOENIX_PROJECT_NAME=dupixent-drugsense" \
  --set-secrets "LITELLM_MASTER_KEY=litellm-master-key:latest" \
  --set-secrets "LANGSMITH_API_KEY=langsmith-api-key:latest" \
  --memory 1Gi \
  --cpu 1 \
  --timeout 300 \
  --max-instances 10 \
  --min-instances 0
```

## Configuration Options

### Resource Limits

Adjust based on your needs:
- `--memory`: 512Mi, 1Gi, 2Gi, 4Gi, 8Gi
- `--cpu`: 1, 2, 4, 8
- `--timeout`: Max request timeout (default 300s, max 3600s)

### Scaling

- `--min-instances`: Minimum instances (0 for cost savings, 1+ for reduced cold starts)
- `--max-instances`: Maximum instances to prevent runaway costs
- `--concurrency`: Max concurrent requests per instance (default 80)

### Authentication

- `--allow-unauthenticated`: Public access
- `--no-allow-unauthenticated`: Requires authentication

## Verify Deployment

After deployment, test your service:

```bash
# Get the service URL
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)')

# Test health endpoint
curl $SERVICE_URL/health

# Test chat endpoint
curl -X POST $SERVICE_URL/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is Dupixent used for?"
  }'
```

## Monitoring

View logs:
```bash
gcloud run services logs read $SERVICE_NAME --region $REGION --limit 50
```

View metrics in Cloud Console:
```
https://console.cloud.google.com/run/detail/$REGION/$SERVICE_NAME/metrics
```

## Updating the Service

To update the service with new code:

```bash
# Simply redeploy from source
gcloud run deploy $SERVICE_NAME --source . --region $REGION

# Or update specific settings
gcloud run services update $SERVICE_NAME \
  --region $REGION \
  --memory 2Gi \
  --set-env-vars "NEW_VAR=value"
```

## Troubleshooting

### Container fails to start
- Check logs: `gcloud run services logs read $SERVICE_NAME --region $REGION`
- Verify environment variables are set correctly
- Test locally with Docker first

### High latency or timeouts
- Increase memory/CPU allocation
- Increase `--timeout` value
- Set `--min-instances` to 1 or more to reduce cold starts

### Out of memory errors
- Increase `--memory` allocation
- Check for memory leaks in application code

## Cost Optimization

1. Set `--min-instances 0` for development/staging
2. Use `--max-instances` to cap costs
3. Optimize container size by removing unnecessary dependencies
4. Use Secret Manager instead of environment variables for sensitive data
