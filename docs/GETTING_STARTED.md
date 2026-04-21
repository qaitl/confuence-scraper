# Getting Started Guide

## What is Confluence POC?

A local web tool to discover, select, and batch-export Confluence pages as Markdown files with metadata.

**Key Features:**
- 🌳 **Tree-based explorer** — See page hierarchies and relationships
- ✋ **Progressive selection** — Explore and select pages at your own pace
- 📥 **Smart loading** — Only fetch what you need (titles first, content on export)
- 📄 **Markdown export** — Convert pages to Markdown with YAML metadata
- 🔄 **Automatic linking** — Detect linked pages within content
- 💾 **Local-only** — No cloud storage, everything stays on your machine

---

## Installation

### Prerequisites

- **Python 3.10+**
- **uv package manager** (recommended)
  - Install: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Confluence Cloud instance** with API access
- **Atlassian API token**

### Step 1: Get API Token

1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Copy the token (you'll need it in Step 2)

### Step 2: Clone & Setup

```bash
# Navigate to project directory
cd confluence-poc

# Install dependencies
uv sync

# Copy config template
cp .env.example .env
```

### Step 3: Configure

Edit `.env` and add your Confluence details:

```env
# Required: Your Atlassian API token
CONFLUENCE_TOKEN=your_api_token_here

# Required: Your Confluence Cloud base URL
CONFLUENCE_BASE_URL=https://your-workspace.atlassian.net/wiki/api/v2

# Optional: Customize export directory
EXPORT_DIR=./exports

# Optional: Adjust tree loading limits
MAX_CHILDREN_LIMIT=100
PAGINATION_LIMIT=50
```

### Step 4: Start Server

```bash
uv run confluence-poc
```

**Output:**
```
INFO:     127.0.0.1:8000 - Starting Confluence POC
INFO:     127.0.0.1:8000 - Logs will be written to: ./confluence-poc.log
INFO:     Uvicorn running on http://127.0.0.1:8000
```

Opens automatically at http://127.0.0.1:8000

---

## Basic Workflow

### 1. Start the Server

```bash
uv run confluence-poc
```

### 2. Open the App

Browser opens automatically at http://127.0.0.1:8000

You'll see:
- Input field for Confluence page IDs
- Tree view (empty at first)
- Export button (disabled until pages are selected)

### 3. Discover Pages

Enter Confluence page IDs in the input field:
```
123456, 789012, 345678
```

Click **Discover**

The app fetches page metadata and shows them in the tree.

### 4. Explore Tree

For each page, you can:
- **Expand**: Click the arrow to see children
- **See linked pages**: Pages linked in the content (italic labels)
- **Check selection**: Click checkbox to select

As you expand pages:
- Direct children load (from Confluence hierarchy)
- Linked pages load (from hyperlinks in content)
- All unchecked by default (you choose what to export)

**Example tree:**
```
📄 Dashboard (checked ☑️)
  📄 Getting Started (not checked)
  → Related Article (linked, not checked)
  → FAQ (linked, not checked)
📄 Architecture (checked ☑️)
  📄 System Design (checked ☑️)
  📄 API Reference (not checked)
```

### 5. Select Pages

Check the pages you want to export:
- Checking a page = "include this in export"
- Children of unchecked pages are still visible (for browsing)
- Linked pages help you find related content

**Progress indicator shows:**
- Total pages in tree
- Pages selected for export

### 6. Export

Once you've selected pages, click **Export**

The app will:
1. Fetch full page content
2. Convert HTML to Markdown
3. Add YAML metadata (page ID, date, URL)
4. Save `.md` files to `./exports/`

**Progress shows:**
- "Processing page 2 of 10: Getting Started"
- Errors logged to `confluence-poc.log`
- Files saved as `{page_id}_{title}.md`

### 7. Check Results

Exported files in `./exports/`:

```
exports/
├── 123456_Dashboard.md
├── 345678_System_Design.md
└── ...
```

Each file has metadata at the top:

```markdown
---
confluence_id: "123456"
confluence_url: "https://workspace.atlassian.net/wiki/spaces/SPACE/pages/123456"
title: "Dashboard"
extracted_date: "2026-04-21T15:30:00Z"
extracted_by: "confluence-poc"
---

# Dashboard

Page content in Markdown...
```

---

## Common Tasks

### Export a Single Page

1. Enter page ID: `123456`
2. Click Discover
3. Check the page
4. Click Export

### Export Page + All Children

1. Discover parent page
2. Expand the page (click arrow)
3. Check parent page
4. Also check children you want
5. Click Export

### Find Related Pages

1. Discover a page
2. Expand it
3. Look for **italic** entries (linked pages)
4. Click the arrow next to a linked page to expand it
5. Check related pages
6. Export together

### Re-export with Updates

1. Edit `.md` file locally if needed
2. Update `extracted_date` in metadata
3. Delete old file
4. Re-run export from tool (will overwrite)

---

## Tips & Tricks

### 💡 Bulk Discover

Copy multiple page IDs from Confluence:
- Confluence: Select pages → Copy page ID
- Paste into input field: `123456, 789012, 345678, ...`
- Click Discover (one API call per page)

### 💡 Progressive Exploration

Don't expand everything at once:
- Discover top-level pages first
- Expand only what you need
- System avoids loading 1000s of pages automatically

### 💡 Check Logs

If something fails:
```bash
tail -f confluence-poc.log
```

Shows: API errors, retry attempts, file write failures

### 💡 Update .env on the Fly

Change `.env` and restart server:
```bash
# Ctrl+C to stop
# Edit .env
uv run confluence-poc  # Restarts with new config
```

### 💡 Export to Subdirectory

Change `EXPORT_DIR` in `.env`:
```env
EXPORT_DIR=./exports/my-docs
```

Directory is created automatically if needed.

---

## Troubleshooting

### "Invalid token" Error

**Problem:** `Auth failed - check CONFLUENCE_TOKEN in .env`

**Solution:**
1. Verify token is valid: https://id.atlassian.com/manage-profile/security/api-tokens
2. Copy the *full* token (not truncated)
3. Paste into .env
4. Restart server

### "Page not found"

**Problem:** `Page 999999 not found`

**Solution:**
- Verify page ID in Confluence: Copy from page URL
- Page must be in a space you have access to
- Check API token has "Read" permissions

### "Timeout during export"

**Problem:** Export stops after 1 hour

**Solution:**
```env
EXPORT_TIMEOUT_SECONDS=7200  # 2 hours
```

Increase timeout for large pages.

### "Permission denied: exports/"

**Problem:** Cannot write to export directory

**Solution:**
1. Check directory permissions: `ls -ld ./exports`
2. Or change export directory in .env: `EXPORT_DIR=/tmp/exports`

### "Connection refused"

**Problem:** Cannot connect to Confluence API

**Solution:**
1. Verify `CONFLUENCE_BASE_URL` is correct
2. Check internet connection
3. Verify Confluence is accessible: `curl https://your-workspace.atlassian.net`

---

## API Reference

For programmatic use, see [API.md](./API.md)

**Quick API endpoints:**
- `POST /api/pages/discover` — Add pages
- `GET /api/pages/tree` — Get tree state
- `POST /api/pages/{id}/toggle` — Check/uncheck
- `POST /api/pages/{id}/load-children` — Load children
- `POST /api/export/start` — Start export (Phase 4)

---

## Limitations

**Current (Phase 2):**
- ❌ Export not yet implemented (Phase 4)
- Tree state lost on restart (RAM-based)
- No concurrent users (local tool)
- No request caching

**Planned (Phase 3-5):**
- ✅ Web UI with HTMX
- ✅ Markdown export
- ✅ Progress tracking
- ✅ Error recovery

---

## Getting Help

### Logs

```bash
tail -f confluence-poc.log
```

### API Docs

Once running:
- **Swagger:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

### Run Tests

```bash
uv run pytest tests/ -v
```

### Check Configuration

```bash
# View loaded config
uv run python3 -c "from src.config import settings; print(settings)"
```

---

## Next Steps

- Explore your Confluence instance
- Export a few pages to Markdown
- Check the logs for any issues
- Report problems (Phase 5)

**Enjoy! 🚀**
