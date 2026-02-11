from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel

class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Union[str, int]
    method: str
    params: Dict[str, Any]

class TextPart(BaseModel):
    kind: str = "text"
    text: str

class A2AMessage(BaseModel):
    role: str = "user"
    messageId: str
    parts: List[Dict[str, Any]]
    contextId: Optional[str] = None
    taskId: Optional[str] = None
