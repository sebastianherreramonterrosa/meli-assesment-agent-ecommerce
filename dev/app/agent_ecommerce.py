import json
import uuid
from typing import Annotated, Any, AsyncGenerator, Dict, Generator, List, Literal, Optional, TypedDict

import dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from prompts import CLASSIFIER_PROMPT, COMPARE_AGENT_PROMPT, GENERAL_AGENT_PROMPT, ORDER_AGENT_PROMPT, RECOMMEND_AGENT_PROMPT, SEARCH_AGENT_PROMPT, SUPPORT_AGENT_PROMPT
from pydantic import BaseModel, Field
from tools import (
    TOOLS_BY_NAME,
    buscar_productos,
    buscar_soporte_tecnico,
    comparar_productos,
    consultar_pedido,
    generar_recomendaciones,
    obtener_detalle_producto,
    obtener_perfil_usuario,
    obtener_tracking_pedido,
)

dotenv.load_dotenv()


# ============================================================================
# CONFIGURACIÓN DEL MODELO LLM
# ============================================================================


# Inicializar el modelo
def get_llm(temperature: float = 0.1):
    """Obtiene una instancia del modelo LLM configurado."""
    return ChatAnthropic(model="claude-sonnet-4-20250514", temperature=temperature, max_tokens=4096)


# Estado del agente usando TypedDict
class AgentState(TypedDict):
    """Estado compartido entre todos los nodos del grafo."""

    # Historial de mensajes con reducer para acumular
    messages: Annotated[List, add_messages]
    # Intención clasificada
    intent: Optional[str]
    # Entidades extraídas
    entities: Optional[Dict[str, Any]]
    # Usuario actual (si está identificado)
    user_id: Optional[str]
    # Resultados de herramientas
    tool_results: Optional[Dict[str, Any]]
    # Respuesta final
    final_response: Optional[str]


# ============================================================================
# CLASIFICADOR DE INTENCIÓN
# ============================================================================


class IntentClassification(BaseModel):
    """Esquema para clasificación de intención."""

    intent: Literal["busqueda", "comparacion", "pedido", "soporte", "recomendacion", "general"]
    confidence: float = Field(ge=0, le=1)
    entities: Dict[str, Any] = Field(default_factory=dict)
    reasoning: str


def classify_intent(state: AgentState) -> Dict[str, Any]:
    """Nodo que clasifica la intención del mensaje del usuario."""
    messages = state["messages"]
    last_message = messages[-1]

    # Obtener el contenido del mensaje
    if hasattr(last_message, "content"):
        user_message = last_message.content
    else:
        user_message = str(last_message)

    llm = get_llm(temperature=0)
    structured_llm = llm.with_structured_output(IntentClassification)

    chain = CLASSIFIER_PROMPT | structured_llm

    try:
        result = chain.invoke({"message": user_message})
        return {"intent": result.intent, "entities": result.entities}
    except Exception as e:
        print(f"Error en clasificación: {e}")
        return {"intent": "general", "entities": {}}


# ============================================================================
# AGENTES ESPECIALIZADOS
# ============================================================================


def create_specialized_agent_node(agent_type: str, tools: List, system_prompt: str):
    """Factory para crear nodos de agentes especializados."""

    def agent_node(state: AgentState) -> Dict[str, Any]:
        messages = state["messages"]
        entities = state.get("entities", {})
        user_id = state.get("user_id") or entities.get("usuario_id")

        llm = get_llm(temperature=0.3)
        llm_with_tools = llm.bind_tools(tools)

        # Construir contexto
        context_parts = [f"Entidades extraídas: {json.dumps(entities, ensure_ascii=False)}"]
        if user_id:
            context_parts.append(f"Usuario identificado: {user_id}")

        system_with_context = f"{system_prompt}\n\nContexto actual:\n" + "\n".join(context_parts)

        # Preparar mensajes para el LLM
        llm_messages = [SystemMessage(content=system_with_context)] + list(messages)

        # Invocar el LLM
        response = llm_with_tools.invoke(llm_messages)

        return {"messages": [response], "user_id": user_id}

    return agent_node


# === Prompts de Sistema para cada Agente ===


# === Crear nodos de agentes ===

search_tools = [buscar_productos, obtener_detalle_producto]
compare_tools = [comparar_productos, obtener_detalle_producto, buscar_productos]
order_tools = [consultar_pedido, obtener_tracking_pedido]
support_tools = [buscar_soporte_tecnico]
recommend_tools = [obtener_perfil_usuario, generar_recomendaciones, buscar_productos]

search_agent = create_specialized_agent_node("search", search_tools, SEARCH_AGENT_PROMPT)
compare_agent = create_specialized_agent_node("compare", compare_tools, COMPARE_AGENT_PROMPT)
order_agent = create_specialized_agent_node("order", order_tools, ORDER_AGENT_PROMPT)
support_agent = create_specialized_agent_node("support", support_tools, SUPPORT_AGENT_PROMPT)
recommend_agent = create_specialized_agent_node("recommend", recommend_tools, RECOMMEND_AGENT_PROMPT)
general_agent = create_specialized_agent_node("general", [], GENERAL_AGENT_PROMPT)


# ============================================================================
# NODO DE EJECUCIÓN DE HERRAMIENTAS
# ============================================================================


def tool_executor(state: AgentState) -> Dict[str, Any]:
    """Ejecuta las herramientas llamadas por el agente."""
    messages = state["messages"]
    last_message = messages[-1]

    # Verificar si hay llamadas a herramientas
    if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
        return {"messages": []}

    tool_results = []

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        if tool_name in TOOLS_BY_NAME:
            tool = TOOLS_BY_NAME[tool_name]
            try:
                result = tool.invoke(tool_args)
                tool_results.append(ToolMessage(content=result, tool_call_id=tool_call["id"]))
            except Exception as e:
                tool_results.append(ToolMessage(content=json.dumps({"error": str(e)}), tool_call_id=tool_call["id"]))
        else:
            tool_results.append(ToolMessage(content=json.dumps({"error": f"Herramienta {tool_name} no encontrada"}), tool_call_id=tool_call["id"]))

    return {"messages": tool_results}


# ============================================================================
# FUNCIONES DE ENRUTAMIENTO
# ============================================================================


def route_by_intent(state: AgentState) -> str:
    """Determina el siguiente nodo basado en la intención clasificada."""
    intent = state.get("intent", "general")

    routing_map = {"busqueda": "search_agent", "comparacion": "compare_agent", "pedido": "order_agent", "soporte": "support_agent", "recomendacion": "recommend_agent", "general": "general_agent"}

    return routing_map.get(intent, "general_agent")


def should_continue(state: AgentState) -> str:
    """Determina si el agente debe continuar ejecutando herramientas o finalizar."""
    messages = state["messages"]
    last_message = messages[-1]

    # Si el último mensaje tiene llamadas a herramientas, ejecutarlas
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "execute_tools"

    # Si no hay más herramientas que ejecutar, terminar
    return END


def route_after_tools(state: AgentState) -> str:
    """Determina a qué agente volver después de ejecutar herramientas."""
    intent = state.get("intent", "general")

    routing_map = {"busqueda": "search_agent", "comparacion": "compare_agent", "pedido": "order_agent", "soporte": "support_agent", "recomendacion": "recommend_agent", "general": "general_agent"}

    return routing_map.get(intent, "general_agent")


# ============================================================================
# CONSTRUCCIÓN DEL GRAFO LANGGRAPH
# ============================================================================


def build_agent_ecommerce():
    """Construye y compila el grafo del agente de ecommerce."""

    # Crear el StateGraph
    workflow = StateGraph(AgentState)

    # === Agregar nodos ===
    workflow.add_node("classifier", classify_intent)
    workflow.add_node("search_agent", search_agent)
    workflow.add_node("compare_agent", compare_agent)
    workflow.add_node("order_agent", order_agent)
    workflow.add_node("support_agent", support_agent)
    workflow.add_node("recommend_agent", recommend_agent)
    workflow.add_node("general_agent", general_agent)
    workflow.add_node("execute_tools", tool_executor)

    # === Definir flujo ===

    # Entrada -> Clasificador
    workflow.add_edge(START, "classifier")

    # Clasificador -> Agente apropiado (routing condicional)
    workflow.add_conditional_edges(
        "classifier",
        route_by_intent,
        {
            "search_agent": "search_agent",
            "compare_agent": "compare_agent",
            "order_agent": "order_agent",
            "support_agent": "support_agent",
            "recommend_agent": "recommend_agent",
            "general_agent": "general_agent",
        },
    )

    # Cada agente -> Ejecutar herramientas o finalizar
    for agent_name in ["search_agent", "compare_agent", "order_agent", "support_agent", "recommend_agent", "general_agent"]:
        workflow.add_conditional_edges(agent_name, should_continue, {"execute_tools": "execute_tools", END: END})

    # Después de ejecutar herramientas -> Volver al agente correspondiente
    workflow.add_conditional_edges(
        "execute_tools",
        route_after_tools,
        {
            "search_agent": "search_agent",
            "compare_agent": "compare_agent",
            "order_agent": "order_agent",
            "support_agent": "support_agent",
            "recommend_agent": "recommend_agent",
            "general_agent": "general_agent",
        },
    )

    # Compilar con memoria
    memory = MemorySaver()
    app = workflow.compile(checkpointer=memory)

    return app


# Construir el agente
agent_ecommerce = build_agent_ecommerce()


def chat(message: str, thread_id: str = "default", user_id: Optional[str] = None) -> str:
    """
    Envía un mensaje al agente y obtiene la respuesta.

    Args:
        message: Mensaje del usuario
        thread_id: ID de la conversación (para mantener contexto)
        user_id: ID del usuario (opcional, para personalización)

    Returns:
        Respuesta del agente
    """
    config = {"configurable": {"thread_id": thread_id}}

    # Preparar el estado inicial
    initial_state = {"messages": [HumanMessage(content=message)], "user_id": user_id}

    # Invocar el agente
    result = agent_ecommerce.invoke(initial_state, config)

    # Obtener la última respuesta del asistente
    messages = result["messages"]
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            return msg.content

    return "Lo siento, no pude procesar tu consulta."


def stream_chat(
    message: str,
    thread_id: str = "default",
    user_id: Optional[str] = None,
    include_metadata: bool = False,
) -> Generator[Dict[str, Any], None, None]:
    """
    Versión con streaming real chunk by chunk de la respuesta del LLM.

    Args:
        message: Mensaje del usuario
        thread_id: ID de la conversación
        user_id: ID del usuario
        include_metadata: Si es True, incluye información adicional sobre el proceso

    Yields:
        Diccionarios con los chunks de la respuesta:
        - {"type": "token", "content": "..."} - Token de texto
        - {"type": "tool_call_start", "tool": "...", "args": {...}} - Inicio de llamada a herramienta
        - {"type": "tool_result", "tool": "...", "result": "..."} - Resultado de herramienta
        - {"type": "node", "name": "..."} - Cambio de nodo (si include_metadata=True)
        - {"type": "done", "full_response": "..."} - Fin del streaming
    """
    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {"messages": [HumanMessage(content=message)], "user_id": user_id}

    full_response = ""
    current_node = None

    # Usar stream con stream_mode="messages" para obtener tokens individuales
    for stream_mode, chunk in agent_ecommerce.stream(initial_state, config, stream_mode=["messages", "updates"]):
        if stream_mode == "updates":
            # Detectar cambios de nodo
            for node_name in chunk.keys():
                if node_name != current_node:
                    current_node = node_name
                    if include_metadata:
                        yield {"type": "node", "name": node_name}

                    # Detectar resultados de herramientas
                    if node_name == "execute_tools":
                        node_data = chunk.get(node_name, {})
                        messages = node_data.get("messages", [])
                        for msg in messages:
                            if isinstance(msg, ToolMessage):
                                yield {"type": "tool_result", "tool_call_id": msg.tool_call_id, "result": msg.content}

        elif stream_mode == "messages":
            # chunk es una tupla (message_chunk, metadata)
            message_chunk, metadata = chunk

            # Solo procesar AIMessageChunks
            if isinstance(message_chunk, AIMessageChunk):
                # Streaming de contenido de texto
                if message_chunk.content:
                    content = message_chunk.content
                    # Puede ser string o lista de bloques
                    if isinstance(content, str):
                        full_response += content
                        yield {"type": "token", "content": content}
                    elif isinstance(content, list):
                        for block in content:
                            if isinstance(block, dict) and block.get("type") == "text":
                                text = block.get("text", "")
                                full_response += text
                                yield {"type": "token", "content": text}
                            elif isinstance(block, str):
                                full_response += block
                                yield {"type": "token", "content": block}

                # Detectar inicio de llamadas a herramientas
                if message_chunk.tool_call_chunks:
                    for tool_chunk in message_chunk.tool_call_chunks:
                        # Solo emitir cuando tenemos el nombre de la herramienta
                        if tool_chunk.get("name"):
                            yield {"type": "tool_call_start", "tool": tool_chunk.get("name"), "id": tool_chunk.get("id"), "args": tool_chunk.get("args", {})}

    yield {"type": "done", "full_response": full_response}


def stream_chat_simple(
    message: str,
    thread_id: str = "default",
    user_id: Optional[str] = None,
) -> Generator[str, None, None]:
    """
    Versión simplificada que solo hace yield de los tokens de texto.
    Ideal para mostrar la respuesta en tiempo real en una UI.

    Args:
        message: Mensaje del usuario
        thread_id: ID de la conversación
        user_id: ID del usuario

    Yields:
        Strings con cada token/chunk de la respuesta
    """
    for event in stream_chat(message, thread_id, user_id, include_metadata=False):
        if event["type"] == "token":
            yield event["content"]


async def astream_chat(
    message: str,
    thread_id: str = "default",
    user_id: Optional[str] = None,
    include_metadata: bool = False,
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Versión asíncrona con streaming chunk by chunk.

    Args:
        message: Mensaje del usuario
        thread_id: ID de la conversación
        user_id: ID del usuario
        include_metadata: Si es True, incluye información adicional

    Yields:
        Diccionarios con los chunks de la respuesta (mismo formato que stream_chat)
    """
    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {"messages": [HumanMessage(content=message)], "user_id": user_id}

    full_response = ""
    current_node = None

    async for stream_mode, chunk in agent_ecommerce.astream(initial_state, config, stream_mode=["messages", "updates"]):
        if stream_mode == "updates":
            for node_name in chunk.keys():
                if node_name != current_node:
                    current_node = node_name
                    if include_metadata:
                        yield {"type": "node", "name": node_name}

                    if node_name == "execute_tools":
                        node_data = chunk.get(node_name, {})
                        messages = node_data.get("messages", [])
                        for msg in messages:
                            if isinstance(msg, ToolMessage):
                                yield {"type": "tool_result", "tool_call_id": msg.tool_call_id, "result": msg.content}

        elif stream_mode == "messages":
            message_chunk, metadata = chunk

            if isinstance(message_chunk, AIMessageChunk):
                if message_chunk.content:
                    content = message_chunk.content
                    if isinstance(content, str):
                        full_response += content
                        yield {"type": "token", "content": content}
                    elif isinstance(content, list):
                        for block in content:
                            if isinstance(block, dict) and block.get("type") == "text":
                                text = block.get("text", "")
                                full_response += text
                                yield {"type": "token", "content": text}
                            elif isinstance(block, str):
                                full_response += block
                                yield {"type": "token", "content": block}

                if message_chunk.tool_call_chunks:
                    for tool_chunk in message_chunk.tool_call_chunks:
                        if tool_chunk.get("name"):
                            yield {"type": "tool_call_start", "tool": tool_chunk.get("name"), "id": tool_chunk.get("id"), "args": tool_chunk.get("args", {})}

    yield {"type": "done", "full_response": full_response}


async def astream_chat_simple(
    message: str,
    thread_id: str = "default",
    user_id: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """
    Versión asíncrona simplificada que solo hace yield de tokens de texto.

    Args:
        message: Mensaje del usuario
        thread_id: ID de la conversación
        user_id: ID del usuario

    Yields:
        Strings con cada token/chunk de la respuesta
    """
    async for event in astream_chat(message, thread_id, user_id, include_metadata=False):
        if event["type"] == "token":
            yield event["content"]


def interactive_chat(user_id: Optional[str] = None):
    """
    Inicia una sesión de chat interactiva.

    Args:
        user_id: ID del usuario para personalización
    """

    thread_id = str(uuid.uuid4())

    print("\n" + "=" * 60)
    print("🛒 ASISTENTE DE ECOMMERCE")
    print("=" * 60)
    print("¡Hola! Soy tu asistente de compras. Puedo ayudarte a:")
    print("  • Buscar productos")
    print("  • Comparar opciones")
    print("  • Consultar pedidos")
    print("  • Resolver dudas técnicas")
    print("  • Darte recomendaciones personalizadas")
    print("\nEscribe 'salir' para terminar.")
    print("=" * 60 + "\n")

    while True:
        try:
            user_input = input("\n👤 Tú: ").strip()

            if user_input.lower() in ["salir", "exit", "quit", "q"]:
                print("\n¡Gracias por usar el asistente! ¡Hasta pronto! 👋")
                break

            if not user_input:
                continue

            print("\n🤖 Asistente: ", end="", flush=True)

            # Usar streaming para mostrar la respuesta en tiempo real
            for token in stream_chat_simple(user_input, thread_id, user_id):
                print(token, end="", flush=True)
            print()  # Nueva línea al final

        except KeyboardInterrupt:
            print("\n\n¡Hasta luego! 👋")
            break


def interactive_chat_with_details(user_id: Optional[str] = None):
    """
    Sesión de chat interactiva con detalles del proceso (para debugging).

    Args:
        user_id: ID del usuario para personalización
    """

    thread_id = str(uuid.uuid4())

    print("\n" + "=" * 60)
    print("🛒 ASISTENTE DE ECOMMERCE (MODO DETALLADO)")
    print("=" * 60)
    print("Escribe 'salir' para terminar.")
    print("=" * 60 + "\n")

    while True:
        try:
            user_input = input("\n👤 Tú: ").strip()

            if user_input.lower() in ["salir", "exit", "quit", "q"]:
                print("\n¡Hasta pronto! 👋")
                break

            if not user_input:
                continue

            print("\n--- Procesando ---")

            for event in stream_chat(user_input, thread_id, user_id, include_metadata=True):
                if event["type"] == "node":
                    print(f"\n📍 Nodo: {event['name']}")
                elif event["type"] == "tool_call_start":
                    print(f"\n🔧 Llamando herramienta: {event['tool']}")
                elif event["type"] == "tool_result":
                    result_preview = event["result"][:100] + "..." if len(event["result"]) > 100 else event["result"]
                    print(f"   ✅ Resultado: {result_preview}")
                elif event["type"] == "token":
                    print(event["content"], end="", flush=True)
                elif event["type"] == "done":
                    print("\n--- Fin ---")

        except KeyboardInterrupt:
            print("\n\n¡Hasta luego! 👋")
            break


if __name__ == "__main__":
    import asyncio

    print("\n=== DEMO DE STREAMING ===\n")

    demo_conversation = [
        "Hola, busco una laptop para gaming que no pase de $1000",
        "y uno que sea mayor a 1100?",
    ]

    thread_id = str(uuid.uuid4())

    for i, message in enumerate(demo_conversation, 1):
        print(f"\n{'─'*50}")
        print(f"📝 Mensaje {i}:")
        print(f"👤 Usuario: {message}")
        print(f"\n🤖 Asistente: ", end="", flush=True)

        ## chat (síncrono, sin streaming)
        # response = chat(message, thread_id)
        # if len(response) > 600:
        #     print(response[:600] + "...")
        # else:
        #     print(response)

        ## stream_chat_simple (síncrono, solo tokens)
        # for token in stream_chat_simple(message, thread_id):
        #     print(token, end="", flush=True)
        # print()

        ## stream_chat (síncrono, con metadatos)
        # for event in stream_chat(message, thread_id, include_metadata=True):
        #     if event["type"] == "node":
        #         print(f"\n📍 [{event['name']}] ", end="")
        #     elif event["type"] == "tool_call_start":
        #         print(f"\n🔧 Llamando: {event['tool']}")
        #     elif event["type"] == "tool_result":
        #         print(f"   ✅ Resultado recibido")
        #     elif event["type"] == "token":
        #         print(event["content"], end="", flush=True)
        # print()

        ## astream_chat_simple (asíncrono, solo tokens)
        # async def run_astream_simple():
        #     async for token in astream_chat_simple(message, thread_id):
        #         print(token, end="", flush=True)
        #     print()
        # asyncio.run(run_astream_simple())

        ## astream_chat (asíncrono, con metadatos)
        async def run_astream():
            async for event in astream_chat(message, thread_id, include_metadata=True):
                if event["type"] == "node":
                    print(f"\n📍 [{event['name']}] ", end="")
                elif event["type"] == "tool_call_start":
                    print(f"\n🔧 Llamando: {event['tool']}")
                elif event["type"] == "tool_result":
                    print(f"   ✅ Resultado recibido")
                elif event["type"] == "token":
                    print(event["content"], end="", flush=True)
            print()

        asyncio.run(run_astream())
