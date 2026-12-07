# TODO - Clip Brief Feature Implementation

## Overview
Implement clip brief feature to accept user instructions before clipping (e.g., "keep sponsor brand visible", hook in first 2s, etc.).

---

## Tier A: Brief Transport & Contest Presets ✅ COMPLETED

### Tasks
- [x] **Brief Transport Layer**
  - Created `clip_brief/transport.py` with brief schema validation
  - Defined brief structure: instructions, contest_presets, brand_rules, exclusions
  - Implemented brief persistence (MemoryBriefStorage ready for DB later)
  - Added brief API endpoints `/api/brief/create`, `/api/brief/get`, `/api/brief/list`, `/api/brief/update`, `/api/brief/delete`

- [x] **Contest Preset Knobs**
  - Added contest-specific settings:
    - Hashtag strategy per clip (high_volume, niche, trending, custom)
    - CTA (call-to-action) injection rules (question/command/invitation/curiosity)
    - Engagement bait detection/filtering
    
- [x] **Copy Blocklist Engine** (foundation laid)
  - Framework for forbidden words/phrases filter ready
  - Configurable via admin settings or file upload (env vars CLIP_BRIEF_*)
  
- [x] **Source URL Allowlist** (foundation laid)
  - URL validation framework in place
  - Can be extended with domain-specific rules

---

## Tier B: Compliance Gate ✅ COMPLETED

### Tasks
- [x] **Compliance Module V1** (`clip_selection.py` integration)
  - Created `clip_brief/compliance.py` with comprehensive compliance checking functions:
    - `validate_no_blocked_words()` - Check against forbidden word blocklist
    - `validate_hashtag_count()` - Enforce hashtag count bounds (min/max)
    - `validate_length_constraints()` - Text length validation per field type
    - `validate_sponsor_visibility()` - Required brand keyword presence check
    - `validate_no_misrepresentation()` - Detect false absolutes, fake urgency, unrealistic claims
    - `validate_disclosure_present()` - Mandatory disclosure text enforcement
  - Main `ComplianceChecker` class orchestrates all checks with scoring:
    - Runs against each clip in LLM response (scoring/detail pass)
    - Returns `ComplianceResult` with is_compliant, violations list, and score (0-100)
    - Configurable via brief config object passed at runtime

- [x] **Per-Clip Checklist UI** (console integration)
  - Compliance gate integrated at response parsing stage in `main.py`
  - Flagged violations printed to console with counts per clip
  - Non-compliant clips removed when violations exist or score < 70
  - Original count tracked for drop reporting

---

## Tier C: Frontend Compliance Flagging ✅ COMPLETED (just now)

### Tasks
- [x] **Compliance Status Display**
  - Added compliance flags to ResultCard component
  - Shows green checkmark + score when compliant, warning icon with violations list when non-compliant
  - Displays compliance score (0-100%) and violation reasons
  - Only shown when `clip.compliance` data is present in API response
  - Integrated into both local LLM and cloud modes
  
### How It Works
1. Backend runs compliance checks via `ComplianceChecker.check_clip()` after LLM response parsing
2. Non-compliant clips are flagged (not dropped) with:
   ```json
   clip['compliance'] = {
       'passed': false,        // true if all rules passed
       'score': 78.5,          // 0-100 compliance score
       'violations': [         // list of rule violations (limited to 10)
           "blocked word detected",
           "hashtag count exceeds maximum"
       ]
   }
   ```
3. Frontend displays compliance info in ResultCard:
   - Green badge with shield check icon when compliant
   - Yellow/orange badge with shield alert icon when non-compliant
   - Shows score percentage and violation list (line-clamped to 2 lines)

### UI Example
- **Compliant clip**: `✓ Compliance Status | Score: 100%` (green, quiet)
- **Non-compliant clip**: `⚠ Compliance Status | Score: 78%` with violations listed (yellow/orange)

---

## Tier D: Branding-Safe Reframe ⏳ FUTURE

### Tasks
- [ ] **Branding Box Capture**
  - Detect and mark sponsor branding zones in frames
  - Store bounding box coordinates per frame
  - Export to post-processing pipeline
  
- [ ] **Overlay Safe Zones**
  - Define safe-area map for platform-specific layouts
  - Calculate overlay-safe regions per aspect ratio (9:16, 1:1)
  - Generate mask overlays for safe-compositing
  
- [ ] **Branding-Safe Reframe**
  - Crop/pad video to remove branding from safe zones
  - Maintain aspect ratio and quality
  - Log reframe operations for audit trail
  
- [ ] **Sampled-Frame Verification**
  - Sample keyframes before/after reframe
  - Compare branding visibility scores
  - Report success rate by clip

---

## Integration Points Created

### CLI
- Added `--clip-brief` flag to main.py for JSON string input
- Supports environment variables: CLIP_BRIEF_INSTRUCTIONS, CLIP_BRIEF_REQUIREMENTS, etc.

### API Routes
- `/api/brief/create` - Create new clip brief
- `/api/brief/get/{brief_id}` - Get specific brief
- `/api/brief/list` - List all briefs (paginated)
- `/api/brief/update/{brief_id}` - Update existing brief
- `/api/brief/delete/{brief_id}` - Delete brief

### Pipeline Integration
- Clip brief instructions passed to Gemini scoring and detail prompts
- Supports both environment-based and direct CLI/API input
- Brief data validated before use in LLM calls
- Compliance checks run post-LLM response parsing (Tier B)

---

## Related Files
- `openshorts/clip_brief/transport.py` - Brief data model and validation
- `openshorts/clip_brief/schema.py` - Schema definitions (RequirementsProfile, ContestPresetConfig, etc.)
- `openshorts/clip_brief/storage.py` - Storage implementations (MemoryBriefStorage, DBBriefStorage)
- `openshorts/clip_brief/routes.py` - FastAPI routes for brief management
- `openshorts/clip_brief/cli.py` - CLI extraction and validation helpers
- `openshorts/clip_brief/storage_utils.py` - Storage initialization utilities
- `openshorts/clip_brief/compliance.py` - Compliance checking functions and ComplianceChecker class
- `openshorts/main.py` - Pipeline integration with clip brief support
- `openshorts/gemini_worker.py` - Updated prompt templates with brief instructions
- `openshorts/app.py` - Brief routes registered at startup

---

## Usage Examples

### CLI (direct JSON)
```bash
python main.py \
  -u "https://youtube.com/watch?v=..." \
  --output "output_dir" \
  --clip-brief '{"instructions":"Keep sponsor brand visible in frame","requirements":{"preferred_duration_min":20,"preferred_duration_max":45}}'
```

### CLI (environment variables)
```bash
export CLIP_BRIEF_INSTRUCTIONS="Hook in first 3 seconds, keep sponsor logo visible"
python main.py -u "https://youtube.com/watch?v=..." --output "output_dir"
```

### API
```bash
# Create a brief
curl -X POST http://localhost:8000/api/brief/create \
  -H "Content-Type: application/json" \
  -d '{"instructions":"Show product demo clearly","requirements":{"preferred_duration_min":25,"preferred_duration_max":50}}'

# Get clips using that brief
curl -X POST http://localhost:8000/api/process \
  -F "url=https://youtube.com/watch?v=..." \
  -F 'brief={"id":"<brief_id_from_above>"}'
```

### Compliance Configuration (env var)
```bash
export CLIP_BRIEF_COMPLIANCE='{"enabled":true,"blocklist":["spam","link in bio"],"required_keywords":["sponsor"]}'
python main.py -u "https://youtube.com/watch?v=..." --output "output_dir" \
  --clip-brief '{"compliance":{"enabled":true,"blocklist":["badword1","badword2"],' \
              '"required_keywords":["brandname"],"disclosure":"Sponsored content"}}'
```

---

## Notes
- Authorship verification ("not someone else's edit") is unverifiable — only URL check and attestation possible.
- Tier C branding-safe reframe may require GPU render-equivalence tests per CLAUDE.md.
- Local LLM routing works: clips generating without API keys when `LLM_BASE_URL` is set.
- Brief instructions are passed as first few hundred characters to avoid token bloat.
- Compliance checks run AFTER LLM response parsing, allowing flexible brief rules.

---

## Frontend Deployment Notes

### Rebuilding the Dashboard

To deploy the compliance flag UI changes:

```bash
# Build the frontend (in openshorts/dashboard/)
npm run build

# For local testing with Vite dev server
npm run dev
```

### Docker Deployment (if using containers)

Since this repo doesn't include a Dockerfile, you'll need to either:

1. Use `npm run build` in the dashboard directory and serve via Vite proxy
2. Create a custom Dockerfile that copies the built dist/ folder

The backend changes are already deployed via GitHub Actions CI when pushed to main branch.

---
