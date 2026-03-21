#!/usr/bin/env python3
"""End-to-end smoke test for the legal-document RAG system."""

import asyncio
import json
import time

import requests
import websockets

BACKEND_HTTP_CANDIDATES = ["http://localhost:8001", "http://localhost:8000"]
BACKEND_WS_CANDIDATES = ["ws://localhost:8001/ws", "ws://localhost:8000/ws"]
FRONTEND_URL = "http://localhost:3000"


async def test_complete_system() -> bool:
    print("Testing complete legal-document RAG system")
    print("=" * 60)

    print("\n1. Testing backend health...")
    backend_http = None
    for url in BACKEND_HTTP_CANDIDATES:
        try:
            response = requests.get(f"{url}/health", timeout=5)
            if response.status_code == 200:
                backend_http = url
                print("Backend health check passed")
                print(f"URL: {backend_http}")
                print(f"Response: {response.json()}")
                break
        except Exception:
            continue

    if not backend_http:
        print("Backend health check failed on all candidates")
        return False

    print("\n2. Testing frontend accessibility...")
    try:
        response = requests.get(FRONTEND_URL, timeout=5)
        if response.status_code != 200:
            print(f"Frontend check failed: {response.status_code}")
            return False
        print("Frontend is accessible")
    except Exception as exc:
        print(f"Frontend check failed: {exc}")
        return False

    print("\n3. Testing WebSocket connection and query...")
    for ws_url in BACKEND_WS_CANDIDATES:
        try:
            async with websockets.connect(ws_url) as websocket:
                print("WebSocket connection established:", ws_url)

                question = "What does this legal document regulate?"
                await websocket.send(json.dumps({"question": question}))
                print(f"Sent question: '{question}'")

                responses = []
                start_time = time.time()

                while time.time() - start_time < 30:
                    response = await asyncio.wait_for(websocket.recv(), timeout=12.0)
                    data = json.loads(response)
                    responses.append(data)
                    print(f"Received: {data.get('type', 'unknown')}")

                    if data.get("type") == "final_answer":
                        answer = data.get("payload", {}).get("answer", "No answer provided")
                        print(f"Final answer: {answer[:240]}...")
                        print(f"Total responses: {len(responses)}")
                        print(f"Elapsed: {time.time() - start_time:.2f}s")
                        return True

                    if data.get("type") == "error":
                        error = data.get("payload", {}).get("error", "Unknown error")
                        print(f"Backend returned error: {error}")
                        return False
        except Exception:
            continue

    print("WebSocket test failed for all candidates")
    return False


if __name__ == "__main__":
    print("Starting legal-document RAG system test")
    print("Make sure backend (8001) and frontend (3000) are running")
    print()
    result = asyncio.run(test_complete_system())
    if result:
        print("\nAll tests passed")
    else:
        print("\nSome tests failed")
