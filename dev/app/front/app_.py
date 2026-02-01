import os
import time
import json
import uuid
import requests
import streamlit as st

# ---------------------------------------------------------
# Page setup
# ---------------------------------------------------------
st.set_page_config(
    page_title="MELI E-commerce Agent", 
    page_icon="assets/mercado-libre-favicon.png", 
    layout="wide"
)

# ---------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state["messages"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = str(uuid.uuid4())

# ---------------------------------------------------------
# Sidebar
# ---------------------------------------------------------
with st.sidebar:
    logo_path = os.path.join(os.path.dirname(__file__), "assets", "mercado-libre-logo.png")
    if os.path.exists(logo_path):
        st.image(logo_path, width="content")
    st.markdown("---")
    st.markdown(
        """
        **¡Hola!** Soy tu asistente de compras. Puedo ayudarte a:
        
        - 🔍 **Buscar productos** por categoría, precio o características
        - ⚖️ **Comparar opciones** entre diferentes productos
        - 📦 **Consultar pedidos** y tracking de envíos
        - 🛠️ **Resolver dudas técnicas** sobre productos
        - 💡 **Darte recomendaciones** personalizadas
        
        Escribe tu consulta en el chat y te ayudaré a encontrar lo que necesitas.
        """
    )
    st.markdown("---")
    
    # Botón para nueva conversación
    if st.button("🔄 Nueva conversación", use_container_width=True):
        st.session_state["messages"] = []
        st.session_state["thread_id"] = str(uuid.uuid4())
        st.rerun()
    
    st.caption(f"Thread ID: `{st.session_state['thread_id'][:8]}...`")

# ---------------------------------------------------------
# Main title
# ---------------------------------------------------------
st.title("🛒 MELI E-commerce Agent")
st.caption("Powered by AI · Tu asistente de compras inteligente")

# ---------------------------------------------------------
# Render chat history
# ---------------------------------------------------------
for message in st.session_state["messages"]:
    if message["role"] == "user":
        with st.chat_message("user"):
            st.markdown(message["content"])
    elif message["role"] == "assistant":
        content = message["content"] or {}
        logs = content.get("logs", [])
        assistant_msg = content.get("assistant_message", "")
        elapsed_time = content.get("elapsed_time")

        with st.chat_message("assistant"):
            # Logs del agente en expander expandido
            if logs:
                with st.expander("🔧 Proceso del agente", expanded=True):
                    st.code("\n".join(logs), language="text")

            # Mensaje del asistente
            if assistant_msg:
                st.markdown(assistant_msg)

            if elapsed_time:
                st.caption(f"⏱️ Tiempo de respuesta: {elapsed_time:.2f} segundos")

# ---------------------------------------------------------
# Chat input & request flow (streaming)
# ---------------------------------------------------------
if prompt := st.chat_input("Escribe tu mensaje aquí..."):
    # Guardar mensaje de usuario en el historial
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        url = "http://localhost:8000/chat-stream"
        payload = {
            "user_input": prompt,
            "thread_id": st.session_state["thread_id"],
        }

        # Placeholders para contenido progresivo
        logs_placeholder = st.empty()
        assistant_placeholder = st.empty()
        timer_placeholder = st.empty()

        start_time = time.time()

        logs: list[str] = []
        assistant_text = ""

        with st.spinner("Procesando tu consulta..."):
            try:
                with requests.post(url, json=payload, stream=True) as resp:
                    if resp.status_code != 200:
                        error_msg = f"Error del servidor (HTTP {resp.status_code}): {resp.text}"
                        st.error(error_msg)
                        logs.append(f"❌ {error_msg}")
                    else:
                        for line in resp.iter_lines(decode_unicode=True):
                            if not line or not line.startswith("data: "):
                                continue

                            json_str = line[6:]  # Quitar "data: "
                            try:
                                event = json.loads(json_str)
                            except json.JSONDecodeError:
                                continue

                            event_type = event.get("type")

                            if event_type == "node":
                                node_name = event.get("name", "")
                                logs.append(f"📍 [{node_name}]")

                            elif event_type == "tool_call_start":
                                tool_name = event.get("tool", "")
                                logs.append(f"🔧 Llamando: {tool_name}")

                            elif event_type == "tool_result":
                                logs.append(f"✅ Resultado recibido")

                            elif event_type == "token":
                                assistant_text += event.get("content", "")

                            elif event_type == "done":
                                logs.append(f"🏁 Completado")

                            # === RENDER PROGRESIVO ===

                            # Logs en expander expandido
                            if logs:
                                with logs_placeholder.expander("🔧 Proceso del agente", expanded=True):
                                    st.code("\n".join(logs), language="text")

                            # Respuesta del asistente
                            if assistant_text:
                                assistant_placeholder.markdown(assistant_text)

            except requests.exceptions.ConnectionError:
                error_msg = "No se pudo conectar con el servidor. Asegúrate de que la API esté corriendo en http://localhost:8000"
                st.error(error_msg)
                logs.append(f"❌ {error_msg}")
            except Exception as e:
                error_msg = f"Error: {e}"
                st.error(error_msg)
                logs.append(f"❌ {error_msg}")

        elapsed_time = time.time() - start_time
        timer_placeholder.caption(f"⏱️ Tiempo de respuesta: {elapsed_time:.2f} segundos")

        # Guardar en historial
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": {
                    "logs": logs,
                    "assistant_message": assistant_text,
                    "elapsed_time": elapsed_time,
                },
            }
        )