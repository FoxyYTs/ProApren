from strands import Agent, tool, ToolContext
from strands.models import BedrockModel
from herramientas import PEDIDOS
import asyncio
from strands.agent.conversation_manager import SlidingWindowConversationManager

@tool(context=True)
def mis_pedidos(tool_context: ToolContext) -> str:
    """
    Lista los pedidos del cliente que esta conversando.
    """
    cliente = tool_context.agent.state.get("cliente_id")
    propios = {k: v for k, v in PEDIDOS.items() if v["cliente"] == cliente}
    return str(propios) if propios else "El cliente no tiene pedidos"



modelo = BedrockModel(
    model_id= "global.anthropic.claude-haiku-4-5-20251001-v1:0",
    region_name= "us-east-1",
    temperature= 0.2
)



agente = Agent(
    model=modelo,
    system_prompt=(
        "Eres el asistente de soporte de 'TiendaDemo'. Respondes en español"
        " de forma breve y amable. Si no sabes algo, lo dices." 
    ),
    tools=[mis_pedidos],
    conversation_manager = SlidingWindowConversationManager(window_size = 20),
    callback_handler = None
)

agente.state.set("cliente_id", "Valentina")

async def main():
    for pregunta in ["¿Que Pedidos tengo", "y cual de ellos es el mas caro"]:
        print(f"\n Humano: {pregunta} \n Agente: ", end= "")
        async for evento in agente.stream_async(pregunta):
            if "data" in evento:
                print(evento["data"], end="", flush=True)
            elif "current_tool_use" in evento and evento ["current_tool_use"].get("name"):
                pass
    print(f"\nMensaje en el historial: {len(agente.messages)}")
    
asyncio.run(main())