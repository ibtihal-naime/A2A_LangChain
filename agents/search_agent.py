import uuid
from fastapi import FastAPI
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from common.a2a_types import JsonRpcRequest
from common.agent_card import build_agent_card
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="A2A Search Agent")

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# def fake_search(query: str) -> str:
#     # À remplacer par SerpAPI / DDG / ton service.
#     # Pour benchmark A2A, l'important est l'appel inter-agent et le format de réponse.
#     return f"(search stub) Top résultats pour: {query}\n1) ...\n2) ...\n3) ..."
def real_search(query: str) -> str:
    response = llm.invoke([
        HumanMessage(content=f"Explique brièvement : {query}")
    ])
    return response.content

@app.get("/.well-known/agent-card.json")
async def agent_card():
    return build_agent_card(
        name="Search Agent",
        description="Recherche des informations sur le web (stub benchmark).",
        base_url="http://localhost:8002/",
        skills=[{
            "id": "search",
            "name": "Web Search",
            "description": "Retourne des résultats de recherche pour une requête.",
            "examples": ["A2A protocol JSON-RPC", "LangChain A2A"],
            "version": "1.0.0",
            "url": "http://localhost:8002/a2a"
        }],
        streaming=False
    )

@app.post("/a2a")
async def a2a(req: JsonRpcRequest):
    if req.method != "message/send":
        return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32601, "message": "Method not found"}}

    msg = (req.params or {}).get("message", {})
    query = " ".join([p.get("text","") for p in msg.get("parts", []) if p.get("kind") == "text"]).strip()

    context_id = msg.get("contextId") or str(uuid.uuid4())
    task_id = msg.get("taskId") or str(uuid.uuid4())

    answer = real_search(query)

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
                "name": "search_results",
                "parts": [{"kind": "text", "text": answer}]
            }]
        }
    }
