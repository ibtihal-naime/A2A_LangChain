import os, uuid, json
import re
from fastapi import FastAPI
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from common.a2a_types import JsonRpcRequest
from common.agent_card import build_agent_card
from common.a2a_client import a2a_send, extract_text

load_dotenv()
app = FastAPI(title="A2A Planner Agent")

llm = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), temperature=0.2)

CALC_URL = os.getenv("CALC_A2A_URL", "http://localhost:8001/a2a")
SEARCH_URL = os.getenv("SEARCH_A2A_URL", "http://localhost:8002/a2a")

PLANNER_SYS = """Tu es un Planner multi-agent.
Tu dois décider si l'utilisateur a besoin:
- calculator: pour une expression mathématique
- search: pour récupérer des informations
Réponds UNIQUEMENT en JSON avec le schéma:
{
  "need_calculator": true/false,
  "calculator_expression": "string or empty",
  "need_search": true/false,
  "search_query": "string or empty",
  "final_answer_instruction": "comment synthétiser"
}
"""

@app.get("/.well-known/agent-card.json")
async def agent_card():
    return build_agent_card(
        name="Planner Agent",
        description="Orchestrateur multi-agent via A2A.",
        base_url="http://localhost:8000/",
        skills=[{
            "id": "planner",
            "name": "Planner",
            "description": "Orchestre Calculator et Search via A2A.",
            "examples": ["Calcule 12*(3+4) et explique", "Cherche une définition puis résume"],
            "version": "1.0.0",
            "url": "http://localhost:8000/a2a"
        }],
        streaming=False
    )

@app.post("/a2a")
async def a2a(req: JsonRpcRequest):
    if req.method != "message/send":
        return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32601, "message": "Method not found"}}

    msg = (req.params or {}).get("message", {})
    user_text = " ".join([p.get("text","") for p in msg.get("parts", []) if p.get("kind") == "text"]).strip()

    context_id = msg.get("contextId") or str(uuid.uuid4())
    task_id = msg.get("taskId") or str(uuid.uuid4())

    math_pattern = r"^[0-9\+\-\*/\(\)\.\s]+$"
    
    if re.match(math_pattern, user_text.strip()):
        plan = {
            "need_calculator": True,
            "calculator_expression": user_text,
            "need_search": False,
            "search_query": "",
            "final_answer_instruction": "Affiche le résultat."
        }
    else:
        plan = {
            "need_calculator": False,
            "calculator_expression": "",
            "need_search": True,
            "search_query": user_text,
            "final_answer_instruction": "Affiche les résultats."
        }
    # 1) Plan
    #plan_raw = await llm.ainvoke([
    #    SystemMessage(content=PLANNER_SYS),
    #    HumanMessage(content=user_text),
    #])

    # expr_match = re.search(r"[0-9\+\-\*/\(\)\.]+", user_text)
    # expression = expr_match.group(0) if expr_match else ""

    #Test de l’agent Calculator
    # plan = {
    #     "need_calculator": True,
    #     "calculator_expression": expression,
    #     "need_search": False,
    #     "search_query": "",
    #     "final_answer_instruction": "Affiche le résultat."
    # }

    #Test de l’agent Search
    # plan = {
    #     "need_calculator": False,
    #     "calculator_expression": "",
    #     "need_search": True,
    #     "search_query": user_text,
    #     "final_answer_instruction": "Affiche les résultats."
    # }

    # plan = {
    #     "need_calculator": True,
    #     "calculator_expression": "18/7",
    #     "need_search": True,
    #     "search_query": "arrondi mathématique à 3 décimales",
    #     "final_answer_instruction": "Combine les deux résultats."
    # }

    # 2) Appels A2A
    calc_out = ""
    search_out = ""

    if plan.get("need_calculator") and plan.get("calculator_expression"):
        calc_resp = await a2a_send(CALC_URL, plan["calculator_expression"], context_id=context_id)
        calc_out = extract_text(calc_resp)

    if plan.get("need_search") and plan.get("search_query"):
        search_resp = await a2a_send(SEARCH_URL, plan["search_query"], context_id=context_id)
        search_out = extract_text(search_resp)

    # 3) Choix de la réponse finale
    if calc_out and not search_out:
        answer = calc_out
    elif search_out and not calc_out:
        answer = search_out
    elif calc_out and search_out:
        answer = f"{calc_out}\n\n{search_out}"
    else:
        answer = "Aucune réponse."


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
                "name": "final_answer",
                "parts": [{"kind": "text", "text": answer}]
            }]
        }
    }
