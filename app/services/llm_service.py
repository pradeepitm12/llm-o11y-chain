"""LangChain LLM service with observability."""
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.callbacks import BaseCallbackHandler
from typing import List, Optional, Dict, Any
from lib.langfuse_client import langfuse_handler
from lib.braintrust_client import braintrust_logger
from lib.otel_setup import tracer
from app.config import settings
import time
import json


class ObservabilityCallbackHandler(BaseCallbackHandler):
    """Custom callback handler for additional observability."""
    
    def __init__(self):
        super().__init__()
        self.start_time = None
        self.input_messages = None
        self.output_message = None
    
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> None:
        """Called when LLM starts running."""
        self.start_time = time.time()
        print("[llm-o11y-langchain] LLM call started")
        print(f"[llm-o11y-langchain] Debug: serialized keys: {list(serialized.keys()) if serialized else 'None'}")
    
    def on_llm_end(self, response, **kwargs: Any) -> None:
        """Called when LLM ends running."""
        duration = (time.time() - self.start_time) * 1000 if self.start_time else 0
        print(f"[llm-o11y-langchain] LLM call ended, response type: {type(response)}")
        print(f"[llm-o11y-langchain] Response attributes: {dir(response) if response else 'None'}")
        
        # Log to Braintrust
        if not braintrust_logger:
            print("[llm-o11y-langchain] WARNING: braintrust_logger is None!")
            return
            
        if not self.input_messages:
            print("[llm-o11y-langchain] WARNING: input_messages is None or empty!")
            return
            
        try:
            input_text = "\n".join([msg.content for msg in self.input_messages if hasattr(msg, 'content')])
            print(f"[llm-o11y-langchain] Input text length: {len(input_text)}")
            
            # Extract output text from response
            # New LangChain API: response is LLMResult with generations
            output_text = ""
            if hasattr(response, 'generations') and response.generations:
                print("[llm-o11y-langchain] Found 'generations' attribute")
                # Handle list of generations
                for gen_list in response.generations:
                    if gen_list:
                        for gen in gen_list:
                            if hasattr(gen, 'text'):
                                output_text += gen.text
                            elif hasattr(gen, 'message') and hasattr(gen.message, 'content'):
                                output_text += gen.message.content
            elif hasattr(response, 'content'):
                print("[llm-o11y-langchain] Found 'content' attribute")
                output_text = response.content
            elif hasattr(response, 'text'):
                print("[llm-o11y-langchain] Found 'text' attribute")
                output_text = response.text
            else:
                # Fallback: try to stringify
                output_text = str(response) if response else ""
                print(f"[llm-o11y-langchain] Warning: Unexpected response structure: {type(response)}")
                print(f"[llm-o11y-langchain] Response repr: {repr(response)[:200]}")
            
            print(f"[llm-o11y-langchain] Extracted output text length: {len(output_text)}")
            
            if output_text:
                print("[llm-o11y-langchain] Attempting to log to Braintrust...")
                braintrust_logger.log(
                    input={"messages": input_text},
                    output=output_text,
                    tags=["chat-completion", "callback"],
                    metadata={
                        "model": "gpt-3.5-turbo",
                        "provider": "openai",
                        "name": "chat-completion",
                    },
                    metrics={
                        "duration": duration,
                    },
                )
                print("[llm-o11y-langchain] ✅ Braintrust trace logged successfully via callback")
            else:
                print(f"[llm-o11y-langchain] ❌ Warning: Empty output text, response type: {type(response)}")
        except Exception as e:
            import traceback
            print(f"[llm-o11y-langchain] ❌ Error logging to Braintrust: {e}")
            print(f"[llm-o11y-langchain] Traceback: {traceback.format_exc()}")
    
    def on_llm_error(self, error: Exception, **kwargs: Any) -> None:
        """Called when LLM errors."""
        duration = (time.time() - self.start_time) * 1000 if self.start_time else 0
        
        # Log error to Braintrust
        if braintrust_logger and self.input_messages:
            try:
                input_text = "\n".join([msg.content for msg in self.input_messages if hasattr(msg, 'content')])
                
                braintrust_logger.log(
                    input={"messages": input_text},
                    output=None,
                    error=str(error),
                    tags=["chat-completion", "error"],
                    metadata={
                        "model": "gpt-3.5-turbo",
                        "provider": "openai",
                        "name": "chat-completion",
                    },
                    metrics={
                        "duration": duration,
                    },
                )
            except Exception as e:
                print(f"[llm-o11y-langchain] Error logging error to Braintrust: {e}")


def create_llm_chain(messages: List[BaseMessage], model: str = "gpt-3.5-turbo"):
    """Create LangChain LLM with observability callbacks."""
    
    # Collect callbacks
    callbacks = []
    
    # Add Langfuse handler if available
    if langfuse_handler:
        callbacks.append(langfuse_handler)
    
    # Add custom observability handler
    observability_handler = ObservabilityCallbackHandler()
    observability_handler.input_messages = messages
    callbacks.append(observability_handler)
    
    # Create LLM with callbacks
    llm = ChatOpenAI(
        model=model,
        temperature=0.7,
        api_key=settings.openai_api_key,
        callbacks=callbacks,
    )
    
    return llm


async def chat_completion(messages: List[BaseMessage], model: str = "gpt-3.5-turbo"):
    """Execute chat completion with full observability."""
    
    # Create OpenTelemetry span (for SigNoz)
    with tracer.start_as_current_span("chat-completion") as span:
        span.set_attribute("model", model)
        span.set_attribute("provider", "openai")
        span.set_attribute("message_count", len(messages))
        
        # Create Datadog LLMObs task span (for Datadog LLM Observability)
        # Reference: https://docs.datadoghq.com/llm_observability/instrumentation/sdk/?tab=python
        try:
            from ddtrace.llmobs import LLMObs
            
            # Extract input text for LLMObs
            input_text = "\n".join([msg.content for msg in messages if hasattr(msg, 'content')])
            
            # Create a task span for LLM completion
            # Reference: https://docs.datadoghq.com/llm_observability/instrumentation/sdk/?tab=python#task-span
            with LLMObs.task(name="chat-completion") as llmobs_span:
                # Annotate the span with LLM-specific metadata
                # Reference: https://docs.datadoghq.com/llm_observability/instrumentation/sdk/?tab=python#annotating-a-span
                llmobs_span.set_tag("llm.request.model", model)
                llmobs_span.set_tag("llm.request.provider", "openai")
                llmobs_span.set_tag("llm.request.input", input_text)
                # Create LLM chain
                llm = create_llm_chain(messages, model)
                
                # Invoke LLM
                response = await llm.ainvoke(messages)
                
                # Annotate the LLMObs span with output
                if hasattr(response, 'content'):
                    llmobs_span.set_tag("llm.response.output", response.content)
                    llmobs_span.set_tag("llm.response.output_length", len(response.content))
                
        except ImportError:
            # LLMObs not available, continue without it
            print("[llm-o11y-langchain] LLMObs not available, using fallback")
            llm = create_llm_chain(messages, model)
            response = await llm.ainvoke(messages)
        except Exception as e:
            # LLMObs error, log but continue
            print(f"[llm-o11y-langchain] LLMObs span error: {e}")
            import traceback
            traceback.print_exc()
            llm = create_llm_chain(messages, model)
            response = await llm.ainvoke(messages)
        
        try:
            
            # Set span attributes
            span.set_attribute("status", "success")
            if hasattr(response, 'content'):
                span.set_attribute("response_length", len(response.content))
            
            # ALWAYS Log to Braintrust directly (more reliable than callbacks)
            from lib.braintrust_client import braintrust_logger
            if braintrust_logger:
                try:
                    input_text = "\n".join([msg.content for msg in messages if hasattr(msg, 'content')])
                    output_text = response.content if hasattr(response, 'content') else str(response)
                    
                    braintrust_logger.log(
                        input={"messages": input_text},
                        output=output_text,
                        tags=["chat-completion", "direct"],
                        metadata={
                            "model": model,
                            "provider": "openai",
                            "name": "chat-completion",
                        },
                    )
                    print("[llm-o11y-langchain] ✅ Braintrust logged directly from chat_completion")
                except Exception as e:
                    import traceback
                    print(f"[llm-o11y-langchain] ❌ Error in Braintrust direct logging: {e}")
                    print(f"[llm-o11y-langchain] Traceback: {traceback.format_exc()}")
            else:
                print("[llm-o11y-langchain] ⚠️  Braintrust logger not available")
            
            return response
            
        except Exception as e:
            span.set_attribute("status", "error")
            span.set_attribute("error", str(e))
            span.record_exception(e)
            raise


async def stream_chat_completion(messages: List[BaseMessage], model: str = "gpt-3.5-turbo"):
    """Execute streaming chat completion with full observability."""
    
    # Create OpenTelemetry span (for SigNoz)
    with tracer.start_as_current_span("chat-completion-stream") as span:
        span.set_attribute("model", model)
        span.set_attribute("provider", "openai")
        span.set_attribute("message_count", len(messages))
        span.set_attribute("streaming", True)
        
        # Create Datadog LLMObs task span for streaming
        try:
            from ddtrace.llmobs import LLMObs
            input_text = "\n".join([msg.content for msg in messages if hasattr(msg, 'content')])
            
            with LLMObs.task(name="chat-completion-stream") as llmobs_span:
                llmobs_span.set_tag("llm.request.model", model)
                llmobs_span.set_tag("llm.request.provider", "openai")
                llmobs_span.set_tag("llm.request.input", input_text)
                llmobs_span.set_tag("llm.request.streaming", True)
                
                # Create LLM chain
                llm = create_llm_chain(messages, model)
                
                # Stream LLM response
                full_response = ""
                async for chunk in llm.astream(messages):
                    if hasattr(chunk, 'content'):
                        full_response += chunk.content
                        yield chunk
                
                # Annotate with final output
                if full_response:
                    llmobs_span.set_tag("llm.response.output", full_response)
                    llmobs_span.set_tag("llm.response.output_length", len(full_response))
        except (ImportError, Exception) as e:
            # Fallback if LLMObs not available
            if "ImportError" not in str(type(e)):
                print(f"[llm-o11y-langchain] LLMObs streaming error: {e}")
            llm = create_llm_chain(messages, model)
            full_response = ""
            async for chunk in llm.astream(messages):
                if hasattr(chunk, 'content'):
                    full_response += chunk.content
                    yield chunk
        
        try:
            
            # Set span attributes
            span.set_attribute("status", "success")
            span.set_attribute("response_length", len(full_response))
            
            # Log to Braintrust for streaming
            from lib.braintrust_client import braintrust_logger
            if braintrust_logger and full_response:
                try:
                    input_text = "\n".join([msg.content for msg in messages if hasattr(msg, 'content')])
                    braintrust_logger.log(
                        input={"messages": input_text},
                        output=full_response,
                        tags=["chat-completion", "streaming"],
                        metadata={
                            "model": model,
                            "provider": "openai",
                            "streaming": True,
                            "name": "chat-completion-stream",
                        },
                    )
                    print("[llm-o11y-langchain] ✅ Braintrust logged streaming completion")
                except Exception as e:
                    import traceback
                    print(f"[llm-o11y-langchain] ❌ Error in Braintrust streaming log: {e}")
                    print(f"[llm-o11y-langchain] Traceback: {traceback.format_exc()}")
            
        except Exception as e:
            span.set_attribute("status", "error")
            span.set_attribute("error", str(e))
            span.record_exception(e)
            raise





