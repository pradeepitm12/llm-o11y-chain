# LLM Observability with LangChain

A Python FastAPI application demonstrating observability for AI/LLM interactions using LangChain, with integrations to SigNoz, Datadog, Langfuse, and Braintrust.

## Features

- 🤖 **AI Chat Interface** - Interactive chat powered by OpenAI GPT-3.5-turbo via LangChain
- 📊 **Full Observability** - Automatic tracing of all AI function calls
- 🔍 **OpenTelemetry Integration** - Standardized telemetry collection
- 📈 **Multi-Platform Observability** - Send traces to SigNoz, Datadog, Langfuse, and Braintrust simultaneously
- ⚡ **Streaming Responses** - Real-time AI responses with streaming support

## Prerequisites

- Python 3.9+ 
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))
- Observability setup (at least one):
  - **SigNoz**: Account with ingestion key ([Sign up](https://signoz.io/cloud/)) or self-hosted instance
  - **Datadog**: Account with API key ([Get API key](https://app.datadoghq.com/organization-settings/api-keys))
  - **Langfuse**: Account ([Sign up](https://langfuse.com)) or self-hosted instance
  - **Braintrust**: Account with API key ([Get API key](https://www.braintrust.dev))

## Quick Start

### 1. Clone and Install

```bash
cd llm-o11y-chain
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:

```env
# Required: OpenAI API Key
OPENAI_API_KEY=sk-your-openai-key-here

# SigNoz Configuration (optional)
SIGNOZ_ENDPOINT=https://ingest.us.signoz.cloud:443/v1/traces
SIGNOZ_INGESTION_KEY=your-signoz-ingestion-key

# Datadog Configuration (optional)
DATADOG_API_KEY=your_datadog_api_key_here
DATADOG_SITE=datadoghq.com  # or datadoghq.eu for EU

# Langfuse Configuration (optional)
LANGFUSE_SECRET_KEY=your-langfuse-secret-key
LANGFUSE_PUBLIC_KEY=your-langfuse-public-key
LANGFUSE_BASE_URL=https://cloud.langfuse.com

# Braintrust Configuration (optional)
BRAINTRUST_API_KEY=sk-your-braintrust-api-key
BRAINTRUST_PROJECT_NAME=llm-o11y-chain

# OpenTelemetry Configuration
OTEL_SERVICE_NAME=llm-o11y-chain
```

**Note:** You can configure all observability platforms simultaneously. Traces will be sent to all configured destinations automatically.

### 3. Run the Application

```bash
uvicorn app.main:app --reload --port 8000
```

Or use the Python module:

```bash
python -m app.main
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

### 4. Test the API

**Non-streaming request:**
```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "What is 1+1?"}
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
      {"role": "user", "content": "What is 1+1?"}
    ],
    "stream": true
  }'
```

### 5. View Traces

**In SigNoz:**
1. Start chatting with the AI assistant
2. Open your SigNoz dashboard
3. Navigate to the **Traces** section
4. Filter by service name: `llm-o11y-chain`
5. Click on any trace to see detailed span information

**In Datadog (if configured):**
1. Open [Datadog APM](https://app.datadoghq.com/apm)
2. Navigate to **Traces** or **Services**
3. Filter by service: `llm-o11y-chain`
4. View detailed trace information

**In Langfuse (if configured):**
1. Open your Langfuse dashboard
2. Navigate to **Traces** or **Sessions**
3. View detailed LLM call information

**In Braintrust (if configured):**
1. Open your Braintrust dashboard
2. Navigate to your project
3. View logged traces and metrics

## Project Structure

```
llm-o11y-chain/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app entry point
│   ├── config.py               # Configuration management
│   ├── routes/
│   │   ├── __init__.py
│   │   └── chat.py             # Chat API endpoint
│   └── services/
│       ├── __init__.py
│       └── llm_service.py      # LangChain LLM service
├── lib/
│   ├── __init__.py
│   ├── otel_setup.py           # OpenTelemetry setup (SigNoz/Datadog)
│   ├── langfuse_client.py      # Langfuse integration
│   └── braintrust_client.py    # Braintrust integration
├── requirements.txt
├── .env.example
└── README.md
```

## How It Works

### OpenTelemetry Instrumentation

The `lib/otel_setup.py` file automatically sets up OpenTelemetry when the app starts:
- Configures trace exporter(s) to send data to SigNoz and/or Datadog
- Uses environment variables for flexible configuration
- Supports dual export - sends traces to both destinations simultaneously
- Supports both SigNoz Cloud and self-hosted instances
- Supports all Datadog sites (US, EU, etc.)

### LangChain Observability

The `app/services/llm_service.py` integrates observability:
- **Langfuse**: Uses `CallbackHandler` for automatic tracing
- **Braintrust**: Manual logging via custom callback handler
- **OpenTelemetry**: Custom spans for LLM calls
- All platforms capture input, output, metadata, and metrics

### Observability Flow

1. Request comes in → OpenTelemetry span created
2. LangChain chain invoked → Langfuse callback handler captures trace
3. LLM response received → Braintrust logs the completion
4. Response returned → All observability data sent to respective platforms

## Development

### Running in Development Mode

```bash
uvicorn app.main:app --reload --port 8000
```

### Running Tests

```bash
# Add tests as needed
pytest
```

## Differences from TypeScript Version

| Aspect | TypeScript/Next.js | Python/LangChain |
|--------|-------------------|------------------|
| **Framework** | Next.js API routes | FastAPI endpoints |
| **LLM SDK** | Vercel AI SDK | LangChain |
| **OTel Setup** | `@vercel/otel` | `opentelemetry-sdk` |
| **Langfuse** | Direct SDK | Callback handler |
| **Braintrust** | Manual logging | Manual logging |
| **Streaming** | Vercel AI SDK streams | LangChain streaming + FastAPI |

## License

MIT





