import uuid
import httpx

def build_send_payload(text: str, context_id: str | None = None, task_id: str | None = None):
    msg = {
        "role": "user",
        "messageId": str(uuid.uuid4()),
        "parts": [{"kind": "text", "text": text}],
    }
    if context_id:
        msg["contextId"] = context_id
    if task_id:
        msg["taskId"] = task_id

    return {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "message/send",
        "params": {"message": msg},
    }

def extract_text(resp: dict) -> str:
    result = (resp.get("result") or {})
    for art in (result.get("artifacts") or []):
        for part in (art.get("parts") or []):
            if part.get("kind") == "text" and part.get("text"):
                return part["text"]
    return "(no text)"

async def a2a_send(url: str, text: str, context_id: str | None = None, task_id: str | None = None):
    payload = build_send_payload(text, context_id=context_id, task_id=task_id)
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(url, json=payload, headers={"Accept": "application/json"})
        r.raise_for_status()
        data = r.json()
    return data
