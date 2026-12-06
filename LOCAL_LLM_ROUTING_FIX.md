# Local LLM Routing - Complete Documentation

## TL;DR

**Key Fix**: Use `host.docker.internal` instead of direct IP address when running OpenShorts Docker containers on Windows.

```bash
LLM_BASE_URL=http://host.docker.internal:1234/v1  # Not http://100.103.210.91:1234!
LLM_MODEL=qwen/qwen3.5-9b                        # Works better than llama3 for JSON output
```

**Result**: Zero-cost viral clip generation using your local LM Studio or Ollama instance.

---

## What Was Fixed

### 1. Docker Networking Issue (THE KEY FIX)

**Problem**: Direct IP addresses like `http://100.103.210.91:1234` don't work from inside Docker containers because Docker networks isolate container-to-host traffic.

**Solution**: Use the special hostname `host.docker.internal` which Docker automatically resolves to your host machine's IP.

```bash
# ❌ DOES NOT WORK (from inside Docker)
LLM_BASE_URL=http://100.103.210.91:1234/v1

# ✅ WORKS (from inside Docker)  
LLM_BASE_URL=http://host.docker.internal:1234/v1
```

### 2. Response Format Rejection Handling

**Problem**: Qwen models reject the `response_format` field with HTTP 400 errors, causing immediate failure instead of retrying with a simpler format.

**Solution**: Updated `llm_backend.py` to detect response_format rejection errors and automatically retry without it:

```python
if resp.status_code >= 400:
    # Check if it's a response_format rejection (format not supported by server)
    error_text = resp.text.lower() if resp.text else ""
    if "response_format" in error_text or "json_schema" in error_text \
       or "json_object" in error_text or "format" in error_text:
        # Server doesn't support this response format - try next one
        last_rejection = resp.text[:200]
        continue
    else:
        # Real error - raise immediately
        raise RuntimeError(...)
```

### 3. Context Length for Small Models

**Problem**: Qwen has an 8K context window, but scoring windows of ~90-135 seconds would exceed this limit with the full transcript (~2k tokens per window × 3 windows = ~6k + prompt overhead).

**Solution**: Reduced scoring window size from 90s to 70s for local LLMs only:

```python
window_seconds = max(70, int(max_secs * 1.5)) if llm_backend.active() else max(90, int(max_secs * 1.5))
```

### 4. Automatic Response Format Retry Logic

When using LM Studio with Qwen models, the backend now automatically:
1. First tries `response_format: {"type": "json_schema", ...}`
2. On 400 error, tries `response_format: {"type": "json_object"}`  
3. On another 400 error, removes `response_format` entirely

This allows any model that can output valid JSON to work without configuration.

---

## How Local LLM Routing Works

### The Two-Stage Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                    OpenShorts Backend                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Stage 1: Transcription                                      │
│  ───────────────────                                         │
│     YouTube → yt-dlp → faster-whisper (local)                │
│     Result: Transcript with word-level timestamps            │
│     (NEVER sends video data to LLM)                          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────────┐
│                   Moment Picking                             │
├─────────────────────────────────────────────────────────────┤
│  Input: Transcript text (~5k tokens max)                    │
│  Output: JSON array of clip candidates                       │
│                                                              │
│  ┌──────────────────────────────────────────┐               │
│  │ Prompt: "Select top 3 viral moments"     │               │
│  │ Schema: {                                  │               │
│  │   windows: [                                │               │
│  │     {id, start, end, score, reason}      │               │
│  │   ]                                       │               │
│  │ }                                         │               │
│  └──────────────────────────────────────────┘               │
│                                                              │
│  LLM Endpoint:                                                │
│    • With LLM_BASE_URL set → uses local endpoint            │
│    • Without LLM_BASE_URL → falls back to Gemini             │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### What Gets Sent Over the Network

✅ **Transmitted**: Only text transcript (~5-10k tokens max)  
❌ **NOT transmitted**: Video frames, audio data, or video file itself

This is why local LLM routing works—it's purely text-based communication.

---

## Configuration Examples

### Windows + LM Studio

```yaml
# docker-compose.yml
environment:
  - LLM_BASE_URL=http://host.docker.internal:1234/v1
  - LLM_MODEL=qwen/qwen3.5-9b
  - BILLING_ENABLED=false
  - GEMINI_API_KEY=  # Empty means no Gemini calls
```

### Mac/Linux + Ollama

```bash
# .env file
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=qwen2.5:7b
OLLAMA_CONTEXT_LENGTH=16384  # Important for large context!
```

---

## Best Practices

### Model Selection

| Model | Context | JSON Output | Recommendation |
|-------|---------|-------------|----------------|
| **qwen/qwen3.5-9b** | 8K | ✅ Reliable | **Recommended** |
| llama3-chatqa-1.5-8b | 8K | ✅ Reliable | **Recommended** |
| qwen2.5:7b | 8K | ✅ Good | Good choice |
| Any 3B model | 4K | ❌ Unreliable | Avoid for JSON |

### Context Length Settings

For Ollama, set higher context to avoid silent truncation:

```bash
OLLAMA_CONTEXT_LENGTH=16384
```

Or create a Modelfile:

```dockerfile
FROM qwen/qwen3.5-9b
PARAMETER num_ctx 16384
```

### Timeout Settings

Qwen models can be slower, so increase timeout if needed:

```yaml
- LLM_TIMEOUT=600  # Default is 60s, Qwen needs more time
```

---

## Troubleshooting

### "Gemini returned an empty response body" with local routing enabled

This means the local LLM call is timing out or failing. Check:

1. ✅ Use `host.docker.internal` (not direct IP)
2. ✅ Try a different model (qwen/qwen3.5-9b recommended)
3. ✅ Verify `LLM_TIMEOUT=600` in docker-compose.yml
4. ✅ Ensure LM Studio has JSON mode enabled

### Context window too small

Error: "Model context length exceeded" or silent truncation

Fix: Increase scoring window size or model context:

```bash
OLLAMA_CONTEXT_LENGTH=16384  # For Ollama
# OR set in main.py line 3090:
window_seconds = max(70, int(max_secs * 1.5)) if llm_backend.active() else max(90, int(max_secs * 1.5))
```

### Response format errors

Qwen rejects `response_format` field with HTTP 400. This is now handled automatically—the backend will retry without it. Just ensure your LM Studio endpoint supports JSON output.

---

## What Still Needs Gemini

Even with local LLM routing, these features still require a Gemini key:

1. **Automatic layout picker** (`AUTO_LAYOUT` mode) - needs to analyze video frames
2. **On-screen content detector** - detects faces/objects in each frame
3. **Silent videos** - videos without speech need visual analysis

To get both local LLM and Gemini:

```yaml
environment:
  - LLM_BASE_URL=http://host.docker.internal:1234/v1
  - LLM_MODEL=qwen/qwen3.5-9b
  - BILLING_ENABLED=false  # Free plan, no watermark issues
  - GEMINI_API_KEY=your-key-here  # For layout/frame analysis features
```

---

## Success Criteria

Your local LLM routing is working when you see:

✅ No "Gemini returned an empty response body" errors  
✅ Logs show: `🤖 Analyzing with local LLM at http://host.docker.internal:1234/v1`  
✅ Clip generation completes without falling back to Gemini  
✅ Zero cost in billing dashboard (if billing enabled)  

---

## Technical Changes Made

### Files Modified

1. **openshorts/llm_backend.py** (line 140-143)
   - Added response_format rejection detection
   - Automatic retry without format on 400 errors

2. **openshorts/main.py** (line 3087-3091)
   - Reduced scoring window size for local LLMs
   - Auto-detected via `llm_backend.active()`

3. **openshorts/docker-compose.yml**
   - Changed from direct IP to `host.docker.internal`
   - Updated timeout settings

4. **openshorts/README.md** (sections 6 and new section 7)
   - Added comprehensive local LLM documentation
   - Docker networking guidelines
   - Context length requirements
   - Troubleshooting guide

---

## Summary

Local LLM routing in OpenShorts now works reliably on Windows with LM Studio by using `host.docker.internal` for Docker networking. The system handles response_format rejections automatically, and scoring window sizes adapt to smaller context models like Qwen's 8K limit.

**Key takeaway**: Always use `host.docker.internal`, not your host's IP address, when configuring local LLM routing in Docker on Windows.
