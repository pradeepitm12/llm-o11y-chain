# Quick Setup Guide - Run with All Observability Platforms

This guide will help you set up and run the application with all four observability platforms: SigNoz, Datadog, Langfuse, and Braintrust.

## Step 1: Install Dependencies

```bash
# Create virtual environment (if not already created)
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# OR
# venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Get API Keys

You'll need API keys from all platforms:

### 1. OpenAI (Required)
- Go to: https://platform.openai.com/api-keys
- Create a new API key
- Copy it

### 2. SigNoz
- Sign up at: https://signoz.io/cloud/ (or use self-hosted)
- Go to Settings → Ingestion Keys
- Copy your ingestion key
- Note your endpoint (usually: `https://ingest.us.signoz.cloud:443/v1/traces`)

### 3. Datadog
- Sign up at: https://www.datadoghq.com/
- Go to: Organization Settings → API Keys
- Create a new API key
- Copy it
- Note your site (usually `datadoghq.com` for US, `datadoghq.eu` for EU)

### 4. Langfuse
- Sign up at: https://cloud.langfuse.com (or use self-hosted)
- Go to: Settings → API Keys
- Create a new key pair (Secret Key + Public Key)
- Copy both keys

### 5. Braintrust
- Sign up at: https://www.braintrust.dev
- Go to: Settings → API Keys
- Create a new API key
- Copy it

## Step 3: Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env

# Edit .env file with your actual keys
# Use your preferred editor:
nano .env
# OR
vim .env
# OR
code .env  # If using VS Code
```

Fill in all the values in `.env`:

```env
OPENAI_API_KEY=sk-...your-actual-key...
SIGNOZ_ENDPOINT=https://ingest.us.signoz.cloud:443/v1/traces
SIGNOZ_INGESTION_KEY=...your-actual-key...
DATADOG_API_KEY=...your-actual-key...
DATADOG_SITE=datadoghq.com
LANGFUSE_SECRET_KEY=sk-lf-...your-actual-key...
LANGFUSE_PUBLIC_KEY=pk-lf-...your-actual-key...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
BRAINTRUST_API_KEY=sk-...your-actual-key...
BRAINTRUST_PROJECT_NAME=llm-o11y-chain
OTEL_SERVICE_NAME=llm-o11y-chain
```

## Step 4: Run the Application

```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run the server
uvicorn app.main:app --reload --port 8000
```

You should see output like:
```
INFO:     Started server process
INFO:     Waiting for application startup.
[llm-o11y-chain] SigNoz exporter configured: https://ingest.us.signoz.cloud:443/v1/traces
[llm-o11y-chain] Datadog exporter configured: datadoghq.com
[llm-o11y-chain] Langfuse client initialized
[llm-o11y-chain] Langfuse callback handler initialized
[llm-o11y-chain] Braintrust logger initialized
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

## Step 5: Test the Application

### Option 1: Using curl

**Non-streaming request:**
```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "What is 2+2? Explain briefly."}
    ],
    "stream": false
  }'
```

**Streaming request:**
```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "What is 2+2? Explain briefly."}
    ],
    "stream": true
  }'
```

### Option 2: Using the browser

Open: http://localhost:8000

You'll see a JSON response with available endpoints.

### Option 3: Using Python requests

```python
import requests

response = requests.post(
    "http://localhost:8000/api/chat",
    json={
        "messages": [
            {"role": "user", "content": "What is 2+2? Explain briefly."}
        ],
        "stream": False
    }
)
print(response.json())
```

## Step 6: View Data in Observability Platforms

### SigNoz

1. Open your SigNoz dashboard
2. Navigate to **Traces** section
3. Filter by:
   - Service name: `llm-o11y-chain`
   - Operation: `chat-completion` or `chat-completion-stream`
4. Click on a trace to see:
   - Span details
   - Duration
   - Attributes (model, provider, message_count, etc.)

**What to look for:**
- Service: `llm-o11y-chain`
- Operation: `chat-completion`
- Attributes: `model`, `provider`, `message_count`, `response_length`

### Datadog

1. Open: https://app.datadoghq.com/apm
2. Navigate to **Traces** or **Services**
3. Filter by:
   - Service: `llm-o11y-chain`
   - Operation: `chat-completion`
4. View trace details:
   - Span timeline
   - Tags and attributes
   - Duration metrics

**What to look for:**
- Service: `llm-o11y-chain`
- Resource: `chat-completion`
- Tags: `model`, `provider`, `status`

### Langfuse

1. Open your Langfuse dashboard: https://cloud.langfuse.com
2. Navigate to **Traces** or **Sessions**
3. You'll see:
   - All LLM calls automatically captured
   - Input/output messages
   - Token usage
   - Latency
   - Cost information

**What to look for:**
- Trace list with all chat completions
- Click on a trace to see:
  - Input messages
  - Output response
  - Model used
  - Token counts
  - Duration

### Braintrust

1. Open: https://www.braintrust.dev
2. Navigate to your project: `llm-o11y-chain`
3. Go to **Logs** or **Experiments** section
4. You'll see:
   - All logged completions
   - Input/output pairs
   - Metadata (model, provider)
   - Metrics (duration)

**What to look for:**
- Project: `llm-o11y-chain`
- Log name: `chat-completion`
- Input: Messages
- Output: Response text
- Metrics: Duration in milliseconds

## Troubleshooting

### No data appearing in SigNoz/Datadog?

1. Check that environment variables are set correctly:
   ```bash
   # In your terminal (with venv activated)
   python -c "from app.config import settings; print(f'SigNoz: {settings.signoz_ingestion_key is not None}'); print(f'Datadog: {settings.datadog_api_key is not None}')"
   ```

2. Check server logs for initialization messages:
   - Should see: `[llm-o11y-chain] SigNoz exporter configured`
   - Should see: `[llm-o11y-chain] Datadog exporter configured`

3. Wait a few seconds - traces are batched and sent periodically

### No data in Langfuse?

1. Check that both keys are set:
   ```bash
   python -c "from app.config import settings; print(f'Langfuse Secret: {settings.langfuse_secret_key is not None}'); print(f'Langfuse Public: {settings.langfuse_public_key is not None}')"
   ```

2. Check server logs for: `[llm-o11y-chain] Langfuse callback handler initialized`

### No data in Braintrust?

1. Check API key is set:
   ```bash
   python -c "from app.config import settings; print(f'Braintrust: {settings.braintrust_api_key is not None}')"
   ```

2. Check server logs for: `[llm-o11y-chain] Braintrust logger initialized`

### Application won't start?

1. Make sure all dependencies are installed:
   ```bash
   pip install -r requirements.txt
   ```

2. Check Python version (needs 3.9+):
   ```bash
   python --version
   ```

3. Check for import errors:
   ```bash
   python -c "import app.main"
   ```

## Quick Test Script

Save this as `test_app.py`:

```python
import requests
import json

# Test non-streaming
print("Testing non-streaming request...")
response = requests.post(
    "http://localhost:8000/api/chat",
    json={
        "messages": [
            {"role": "user", "content": "Say hello in one sentence."}
        ],
        "stream": False
    }
)
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")

# Test streaming
print("\n\nTesting streaming request...")
response = requests.post(
    "http://localhost:8000/api/chat",
    json={
        "messages": [
            {"role": "user", "content": "Count from 1 to 5."}
        ],
        "stream": True
    },
    stream=True
)
print(f"Status: {response.status_code}")
for line in response.iter_lines():
    if line:
        print(line.decode('utf-8'))
```

Run it:
```bash
python test_app.py
```

