#!/bin/bash

# Document Assistant API - cURL Examples
# Make sure to set your API_KEY environment variable or replace it in the commands below

API_KEY=${API_KEY:-"test_api_key"}
BASE_URL=${BASE_URL:-"http://localhost:8000"}

echo "=== Document Assistant API - cURL Examples ==="
echo "API Key: $API_KEY"
echo "Base URL: $BASE_URL"
echo ""

# 1. Health Check
echo "1. Health Check:"
curl -X GET "$BASE_URL/health" \
  -H "Content-Type: application/json" \
  -w "\nHTTP Status: %{http_code}\n\n"

# 2. Evaluate - Sync Mode (200)
echo "2. Evaluate - Sync Mode (should return 200):"
curl -X POST "$BASE_URL/v1/evaluate" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "analyze",
    "payload": {
      "document_type": "resume",
      "content": "John Doe, Software Engineer with 5 years experience in Python and FastAPI",
      "requirements": ["Python", "FastAPI", "PostgreSQL"]
    }
  }' \
  -w "\nHTTP Status: %{http_code}\n\n"

# 3. Evaluate - Async Mode with Callback (202)
echo "3. Evaluate - Async Mode with Callback (should return 202):"
curl -X POST "$BASE_URL/v1/evaluate" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "fill",
    "payload": {
      "document_type": "contract",
      "template": "Employment Agreement",
      "missing_fields": ["salary", "start_date", "benefits"]
    },
    "callback_url": "https://webhook.site/your-unique-url",
    "callback_token": "your_callback_secret"
  }' \
  -w "\nHTTP Status: %{http_code}\n\n"

# 4. Evaluate - Simulate Mode
echo "4. Evaluate - Simulate Mode:"
curl -X POST "$BASE_URL/v1/evaluate" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "simulate",
    "payload": {
      "scenario": "document_analysis",
      "input_data": {
        "text": "Sample document content for analysis",
        "metadata": {
          "author": "Test User",
          "date": "2024-01-01"
        }
      }
    }
  }' \
  -w "\nHTTP Status: %{http_code}\n\n"

# 5. Error Test - Invalid Mode (400)
echo "5. Error Test - Invalid Mode (should return 400):"
curl -X POST "$BASE_URL/v1/evaluate" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "invalid_mode",
    "payload": {
      "test": "data"
    }
  }' \
  -w "\nHTTP Status: %{http_code}\n\n"

# 6. Error Test - No Authorization (401)
echo "6. Error Test - No Authorization (should return 401):"
curl -X POST "$BASE_URL/v1/evaluate" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "analyze",
    "payload": {
      "test": "data"
    }
  }' \
  -w "\nHTTP Status: %{http_code}\n\n"

# 7. Error Test - Invalid Token (401)
echo "7. Error Test - Invalid Token (should return 401):"
curl -X POST "$BASE_URL/v1/evaluate" \
  -H "Authorization: Bearer invalid_token" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "analyze",
    "payload": {
      "test": "data"
    }
  }' \
  -w "\nHTTP Status: %{http_code}\n\n"

echo "=== All examples completed ==="
echo ""
echo "To test with ngrok:"
echo "1. Start the API: uvicorn api.main:app --port 8000"
echo "2. In another terminal: ngrok http 8000"
echo "3. Use the ngrok HTTPS URL in the BASE_URL variable above"
echo ""
echo "Example with ngrok:"
echo "BASE_URL=https://abc123.ngrok.io ./curl_examples.sh"

