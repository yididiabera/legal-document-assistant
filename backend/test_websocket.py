#!/usr/bin/env python3
"""Simple WebSocket smoke test for the legal-document RAG backend."""

import asyncio
import json
import sys

import websockets


async def test_websocket() -> bool:
    uri = "ws://localhost:8001/ws"

    try:
        async with websockets.connect(uri) as websocket:
            print("Connected to WebSocket successfully")

            test_message = {"question": "What does this document regulate?"}
            await websocket.send(json.dumps(test_message))
            print("Sent test message:", test_message)

            response_count = 0
            while response_count < 10:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=20.0)
                    data = json.loads(response)
                    print(f"Received: {data.get('type', 'unknown')}")

                    if data.get("type") == "final_answer":
                        answer = data.get("payload", {}).get("answer", "No answer")
                        print("Final answer received")
                        print(f"Answer: {answer[:160]}...")
                        return True

                    if data.get("type") == "error":
                        print("Backend error:", data.get("payload", {}).get("error", "Unknown error"))
                        return False

                    response_count += 1
                except asyncio.TimeoutError:
                    print("Timeout waiting for response")
                    return False
    except Exception as exc:
        print(f"Error: {exc}")
        return False

    return False


async def main():
    print("Testing legal-document RAG WebSocket functionality...")
    success = await test_websocket()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
