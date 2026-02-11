def build_agent_card(name: str, description: str, base_url: str, skills: list, streaming: bool = False):
    # Agent Card = discovery document A2A [A2A Spec](https://a2a-protocol.org/latest/specification/)
    return {
        "name": name,
        "description": description,
        "protocolVersion": "0.3.0",
        "preferredTransport": "JSONRPC",
        "url": base_url,
        "defaultInputModes": ["text", "text/plain"],
        "defaultOutputModes": ["text", "text/plain"],
        "capabilities": {
            "streaming": streaming,
            "pushNotifications": False
        },
        "skills": skills
    }
