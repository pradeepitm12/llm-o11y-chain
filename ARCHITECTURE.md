# Architecture Explanation for Go Developers

## 🚀 Entry Point - Where Code Starts

### Main Entry Point: `app/main.py`

**Think of this like `main.go` in Go**, but with some Python-specific behavior:

```python
# Lines 5-7: These imports trigger initialization
import lib.otel_setup      # Sets up OpenTelemetry (runs immediately)
import lib.langfuse_client # Sets up Langfuse (runs immediately)
import lib.braintrust_client # Sets up Braintrust (runs immediately)
```

**Key Python Concept:** In Python, when you `import` a module, the code at the module level (not inside functions) runs immediately. This is similar to Go's `init()` functions, but happens automatically.

**In Go, this would be:**
```go
import (
    _ "lib/otel_setup"      // init() runs
    _ "lib/langfuse_client" // init() runs
    _ "lib/braintrust_client" // init() runs
)
```

### Starting the Server

**Option 1: Direct execution**
```bash
python -m app.main
# or
python app/main.py
```
This runs the `if __name__ == "__main__":` block (lines 48-50), which starts uvicorn (the ASGI server).

**Option 2: Using uvicorn directly (recommended)**
```bash
uvicorn app.main:app --reload --port 8000
```
- `app.main:app` means: "from the `app.main` module, get the `app` variable"
- Similar to Go's `go run main.go`, but uvicorn is like a production-ready HTTP server

---

## 📐 Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    HTTP Request Arrives                      │
│                    POST /api/chat                            │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│  FastAPI Router (app/routes/chat.py)                        │
│  - Receives request                                         │
│  - Validates JSON body (Pydantic models)                    │
│  - Converts to LangChain message format                     │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│  LLM Service (app/services/llm_service.py)                  │
│  - Creates OpenTelemetry span                               │
│  - Sets up LangChain with callbacks                         │
│  - Calls OpenAI via LangChain                               │
└───────────────────────┬─────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ OpenTelemetry│ │   Langfuse    │ │  Braintrust  │
│   (SigNoz/   │ │  (Callback)   │ │  (Manual)    │
│   Datadog)   │ │               │ │              │
└──────────────┘ └──────────────┘ └──────────────┘
        │               │               │
        └───────────────┼───────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    HTTP Response                             │
│                    (JSON or Stream)                          │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Detailed Flow

### Step 1: Application Startup (`app/main.py`)

```python
# Line 11: Create FastAPI app instance
app = FastAPI(...)
# Similar to: router := gin.New() or mux.NewRouter() in Go

# Line 18-24: Add CORS middleware
app.add_middleware(CORSMiddleware, ...)
# Similar to: router.Use(corsMiddleware) in Go

# Line 27: Include router
app.include_router(chat.router)
# Similar to: router.Mount("/api/chat", chatRouter) in Go
```

**Python vs Go:**
- **Go:** Explicit router setup, middleware chains
- **Python:** Decorators and method chaining (more declarative)

### Step 2: Request Handling (`app/routes/chat.py`)

```python
@router.post("")  # Decorator = route handler
async def chat(request: ChatRequest):
    # This is like: func chatHandler(w http.ResponseWriter, r *http.Request)
```

**Key Differences from Go:**

1. **Decorators (`@router.post`)**: 
   - In Go: `router.POST("/api/chat", chatHandler)`
   - In Python: `@router.post("")` above the function
   - Decorators are functions that wrap other functions

2. **Pydantic Models (`ChatRequest`)**:
   - In Go: You'd use struct tags and JSON unmarshaling
   - In Python: Pydantic automatically validates and parses JSON
   ```python
   class ChatRequest(BaseModel):
       messages: List[Message]
       model: Optional[str] = "gpt-3.5-turbo"
   ```
   - Similar to:
   ```go
   type ChatRequest struct {
       Messages []Message `json:"messages"`
       Model    *string   `json:"model,omitempty"`
   }
   ```

3. **Async/Await**:
   - `async def` = goroutine-friendly function
   - `await` = similar to `<-` channel receive or waiting for a future
   - FastAPI uses async for non-blocking I/O (like Go's goroutines)

### Step 3: LLM Service (`app/services/llm_service.py`)

```python
async def chat_completion(messages, model):
    # Create OpenTelemetry span
    with tracer.start_as_current_span("chat-completion") as span:
        # This is like: span := tracer.StartSpan("chat-completion")
        # defer span.Finish() happens automatically when exiting 'with'
        
        llm = create_llm_chain(messages, model)
        response = await llm.ainvoke(messages)
        # Similar to: response := <-llm.Invoke(messages)
```

**Python Context Managers (`with` statement):**
```python
with tracer.start_as_current_span("chat-completion") as span:
    # Do work
    pass
# span automatically closed here
```

**In Go, this would be:**
```go
span := tracer.StartSpan("chat-completion")
defer span.Finish()
// Do work
```

### Step 4: Observability Integration

#### OpenTelemetry (`lib/otel_setup.py`)

```python
# Module-level code runs on import
tracer = setup_opentelemetry()
# This is like: var tracer = setupOpenTelemetry() in Go
```

**When it runs:** Immediately when `import lib.otel_setup` executes (line 5 of main.py)

#### Langfuse (`lib/langfuse_client.py`)

```python
# Singleton pattern
_langfuse_handler = None  # Module-level variable (like package-level in Go)

def get_langfuse_handler():
    global _langfuse_handler  # Access module-level variable
    if _langfuse_handler is None:
        _langfuse_handler = CallbackHandler(...)
    return _langfuse_handler
```

**In Go, this would be:**
```go
var langfuseHandler *CallbackHandler
var once sync.Once

func GetLangfuseHandler() *CallbackHandler {
    once.Do(func() {
        langfuseHandler = NewCallbackHandler(...)
    })
    return langfuseHandler
}
```

#### Braintrust (`lib/braintrust_client.py`)

Similar singleton pattern, initialized on import.

---

## 🐍 Python Concepts for Go Developers

### 1. **Module System**

**Python:**
```python
from app.routes import chat  # Import module
from app.services.llm_service import chat_completion  # Import function
```

**Go:**
```go
import "app/routes"  // Import package
// Then use: routes.Chat()
```

**Key Difference:** Python imports are more flexible - you can import functions directly.

### 2. **Package Structure**

```
app/
├── __init__.py      # Makes 'app' a package (like package declaration in Go)
├── main.py          # Entry point
├── config.py        # Configuration
├── routes/
│   ├── __init__.py  # Makes 'routes' a package
│   └── chat.py      # Route handlers
└── services/
    ├── __init__.py
    └── llm_service.py
```

**`__init__.py` files:**
- Empty file that marks a directory as a Python package
- Similar to having a `package routes` declaration in Go
- Can contain initialization code

### 3. **Type Hints (Optional but Recommended)**

```python
def convert_messages(messages: List[Message]) -> List[BaseMessage]:
    # messages: List[Message] = parameter type
    # -> List[BaseMessage] = return type
```

**Go equivalent:**
```go
func ConvertMessages(messages []Message) []BaseMessage {
    // ...
}
```

### 4. **Async/Await vs Goroutines**

**Python (async/await):**
```python
async def chat_completion(messages, model):
    response = await llm.ainvoke(messages)  # Wait for result
    return response
```

**Go (goroutines/channels):**
```go
func ChatCompletion(messages []Message, model string) <-chan Response {
    ch := make(chan Response)
    go func() {
        response := llm.Invoke(messages)
        ch <- response
    }()
    return ch
}
```

**Key Difference:**
- Python async/await: Cooperative multitasking (single-threaded event loop)
- Go goroutines: True parallelism (multi-threaded)

### 5. **Error Handling**

**Python:**
```python
try:
    response = await chat_completion(messages, model)
except Exception as e:
    raise HTTPException(status_code=500, detail=str(e))
```

**Go:**
```go
response, err := ChatCompletion(messages, model)
if err != nil {
    http.Error(w, err.Error(), 500)
    return
}
```

**Key Difference:**
- Python: Exceptions (try/except)
- Go: Explicit error returns

### 6. **Dependency Injection**

**Python (FastAPI):**
```python
@app.get("/items/{item_id}")
async def read_item(item_id: int, db: Session = Depends(get_db)):
    # FastAPI automatically injects 'db' by calling get_db()
    return db.query(Item).filter(Item.id == item_id).first()
```

**Go (typical):**
```go
func ReadItem(w http.ResponseWriter, r *http.Request) {
    db := getDB()  // Manual dependency retrieval
    // ...
}
```

---

## 🔍 Request Flow Example

Let's trace a complete request:

```
1. Client sends: POST /api/chat
   {
     "messages": [{"role": "user", "content": "Hello"}],
     "stream": false
   }

2. FastAPI receives request
   → Matches route in app/routes/chat.py
   → Validates JSON against ChatRequest model
   → Calls chat() function

3. chat() function (app/routes/chat.py:39)
   → Converts messages to LangChain format
   → Calls chat_completion() from llm_service

4. chat_completion() (app/services/llm_service.py:104)
   → Creates OpenTelemetry span
   → Creates LLM chain with callbacks
   → Calls OpenAI via LangChain
   → Returns response

5. Observability happens in parallel:
   - OpenTelemetry: Span created, attributes set, sent to SigNoz/Datadog
   - Langfuse: CallbackHandler automatically captures LLM call
   - Braintrust: Custom callback logs the completion

6. Response returned to client
   {
     "choices": [{
       "message": {
         "role": "assistant",
         "content": "Hello! How can I help you?"
       }
     }]
   }
```

---

## 📦 Key Dependencies

| Package | Purpose | Go Equivalent |
|---------|---------|---------------|
| `fastapi` | Web framework | `gin`, `echo`, `gorilla/mux` |
| `uvicorn` | ASGI server | Built into Go's `net/http` |
| `pydantic` | Data validation | Struct tags + JSON unmarshaling |
| `langchain` | LLM framework | Custom SDK wrapper |
| `opentelemetry-*` | Observability | `go.opentelemetry.io/otel` |
| `langfuse` | LLM observability | Custom SDK |
| `braintrust` | LLM observability | Custom SDK |

---

## 🎯 Summary

**Entry Point:** `app/main.py` → Creates FastAPI app → Registers routes → Starts server

**Architecture Pattern:** 
- **Layered:** Routes → Services → External APIs
- **Observability:** Cross-cutting concern (happens at multiple layers)

**Key Python Differences from Go:**
1. Imports execute code (like `init()` functions)
2. Decorators for route registration
3. Async/await for concurrency (vs goroutines)
4. Exceptions vs explicit error returns
5. Dynamic typing (though type hints help)

**Similarities:**
- Package/module structure
- Dependency management (requirements.txt ≈ go.mod)
- HTTP server patterns
- Middleware concepts

