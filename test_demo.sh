#!/bin/bash

# Demo script for testing Phase 2 endpoints
# Run this after starting the server with: uv run confluence-poc

set -e

BASE_URL="http://127.0.0.1:8000"
PAUSE=0.5

echo "🧪 Confluence POC - Phase 2 Endpoint Demo"
echo "=========================================="
echo ""
echo "Make sure the server is running!"
echo "  uv run confluence-poc"
echo ""

# Test 1: Health check
echo "1️⃣  Health Check"
echo "   GET /health"
curl -s "$BASE_URL/health" | jq .
echo ""
sleep $PAUSE

# Test 2: Get empty tree
echo "2️⃣  Get Empty Tree"
echo "   GET /api/pages/tree"
curl -s "$BASE_URL/api/pages/tree" | jq .
echo ""
sleep $PAUSE

# Test 3: Try to discover a page (will fail with test token)
echo "3️⃣  Discover Pages (Expected: Auth Error)"
echo "   POST /api/pages/discover"
echo "   Payload: {\"page_ids\": [\"123456\"]}"
curl -s -X POST "$BASE_URL/api/pages/discover" \
  -H "Content-Type: application/json" \
  -d '{"page_ids": ["123456"]}' | jq .
echo ""
sleep $PAUSE

# Test 4: Try to toggle a page that doesn't exist
echo "4️⃣  Toggle Nonexistent Page (Expected: 404)"
echo "   POST /api/pages/fake-id/toggle"
echo "   Payload: {\"checked\": true}"
curl -s -X POST "$BASE_URL/api/pages/fake-id/toggle" \
  -H "Content-Type: application/json" \
  -d '{"checked": true}' | jq .
echo ""
sleep $PAUSE

# Test 5: Try to load children that don't exist
echo "5️⃣  Load Children (Nonexistent Page - Expected: 404)"
echo "   POST /api/pages/fake-id/load-children"
curl -s -X POST "$BASE_URL/api/pages/fake-id/load-children" \
  -H "Content-Type: application/json" \
  -d '{"load_linked": true}' | jq .
echo ""
sleep $PAUSE

# Test 6: Check that export is not implemented
echo "6️⃣  Export Not Implemented (Expected: 501)"
echo "   POST /api/export/start"
curl -s -X POST "$BASE_URL/api/export/start" \
  -H "Content-Type: application/json" \
  -d '{}' | jq .
echo ""

echo "✅ Demo Complete!"
echo ""
echo "📚 Next Steps:"
echo "  1. Set CONFLUENCE_TOKEN in .env with a real token"
echo "  2. Try discovering real pages: POST /api/pages/discover"
echo "  3. View Swagger docs at: $BASE_URL/docs"
echo "  4. Continue to Phase 3 (UI templates)"
