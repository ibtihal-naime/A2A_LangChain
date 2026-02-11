import os, uuid, ast, operator as op
from fastapi import FastAPI
from dotenv import load_dotenv
from common.a2a_types import JsonRpcRequest
from common.agent_card import build_agent_card

load_dotenv()
app = FastAPI(title="A2A Calculator Agent")

# --- Safe eval minimal (benchmark) ---
_ALLOWED = {
    ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
    ast.Pow: op.pow, ast.USub: op.neg,
}

def _eval(node):
    if isinstance(node, ast.Num):  # py<3.8
        return node.n
    if isinstance(node, ast.Constant):  # py>=3.8
        return node.value
    if isinstance(node, ast.BinOp):
        return _ALLOWED[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp):
        return _ALLOWED[type(node.op)](_eval(node.operand))
    raise ValueError("Expression not allowed")

def safe_calc(expr: str) -> float:
    tree = ast.parse(expr, mode="eval")
    return _eval(tree.body)

@app.get("/.well-known/agent-card.json")
async def agent_card():
    return build_agent_card(
        name="Calculator Agent",
        description="Calcule des expressions mathématiques.",
        base_url="http://localhost:8001/",
        skills=[{
            "id": "calculator",
            "name": "Calculator",
            "description": "Évalue une expression, ex: 12*(3+4).",
            "examples": ["12*(3+4)", "sqrt(2) (non supporté)"],
            "version": "1.0.0",
            "url": "http://localhost:8001/a2a"
        }],
        streaming=False
    )

@app.post("/a2a")
async def a2a(req: JsonRpcRequest):
    if req.method != "message/send":
        return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32601, "message": "Method not found"}}

    msg = (req.params or {}).get("message", {})
    text = " ".join([p.get("text","") for p in msg.get("parts", []) if p.get("kind") == "text"]).strip()

    context_id = msg.get("contextId") or str(uuid.uuid4())
    task_id = msg.get("taskId") or str(uuid.uuid4())

    try:
        result = safe_calc(text)
        answer = f"Résultat: {result}"
    except Exception as e:
        answer = f"Erreur de calcul: {e}"

    return {
        "jsonrpc": "2.0",
        "id": req.id,
        "result": {
            "contextId": context_id,
            "id": task_id,
            "kind": "task",
            "status": {"state": "completed"},
            "artifacts": [{
                "artifactId": str(uuid.uuid4()),
                "name": "calculation",
                "parts": [{"kind": "text", "text": answer}]
            }]
        }
    }
