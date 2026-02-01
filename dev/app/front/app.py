import os
import sys
import time
import json
import uuid
import requests
import streamlit as st
import pandas as pd

# Agregar el directorio padre al path para importar los datos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.products import PRODUCTOS_DB
from data.orders import PEDIDOS_DB
from data.support import SOPORTE_TECNICO_DB

# ---------------------------------------------------------
# Page setup
# ---------------------------------------------------------
st.set_page_config(
    page_title="MELI E-commerce Agent",
    page_icon="assets/mercado-libre-favicon.png",
    layout="wide",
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
    # Logo
    logo_path = os.path.join(os.path.dirname(__file__), "assets", "mercado-libre-logo.png")
    if os.path.exists(logo_path):
        st.image(logo_path, use_container_width=True)

    st.markdown("---")

    # Descripción
    st.markdown(
        """
        **¡Hola!** Soy tu asistente de compras. Puedo ayudarte a:
        
        - 🔍 **Buscar productos**
        - ⚖️ **Comparar opciones**
        - 📦 **Consultar pedidos**
        - 🛠️ **Resolver dudas técnicas**
        - 💡 **Recomendaciones personalizadas**
        """
    )

    st.markdown("---")

    # Nueva conversación
    st.subheader("Regenera la conversación")
    if st.button("🔄 Nueva conversación", use_container_width=True):
        st.session_state["messages"] = []
        st.session_state["thread_id"] = str(uuid.uuid4())
        st.rerun()

    # Thread ID
    st.caption(f"🧵 `{st.session_state['thread_id'][:8]}...`")

    st.markdown("---")
    st.subheader("Consulta al sistente")
    # Input del chat en el sidebar
    prompt = st.chat_input("Escribe tu mensaje...")

# ---------------------------------------------------------
# Helper functions para crear DataFrames
# ---------------------------------------------------------


def get_products_df() -> pd.DataFrame:
    """Convierte la base de datos de productos a DataFrame."""
    data = []
    for p in PRODUCTOS_DB:
        data.append(
            {
                "ID": p["id"],
                "Nombre": p["nombre"],
                "Categoría": p["categoria"],
                "Precio": f"${p['precio']:,.2f}",
                "Stock": p["stock"],
                "Rating": f"⭐ {p['rating']}",
                "Marca": p["marca"],
            }
        )
    return pd.DataFrame(data)


def get_orders_df() -> pd.DataFrame:
    """Convierte la base de datos de pedidos a DataFrame."""
    data = []
    for order_id, order in PEDIDOS_DB.items():
        data.append(
            {
                "ID": order["id"],
                "Usuario": order["usuario_id"],
                "Total": f"${order['total']:,.2f}",
                "Estado": order["estado"],
                "Fecha": order["fecha_pedido"],
                "Envío": order["metodo_envio"],
            }
        )
    return pd.DataFrame(data)


def get_support_df() -> pd.DataFrame:
    """Convierte la base de datos de soporte a DataFrame."""
    data = []
    for key, value in SOPORTE_TECNICO_DB.items():
        num_faqs = len(value.get("preguntas_frecuentes", []))
        data.append(
            {
                "ID": key,
                "Tema": value["tema"],
                "FAQs": num_faqs,
            }
        )
    return pd.DataFrame(data)


# ---------------------------------------------------------
# Main layout: Two columns
# ---------------------------------------------------------
col1, col2 = st.columns([1, 2])

# ---------------------------------------------------------
# Column 1: Context Info (Data Tables)
# ---------------------------------------------------------
with col1:
    st.header("📊 Base de Datos")

    # Tabs para organizar los datos
    tab_products, tab_orders, tab_support = st.tabs(["🛍️ Productos", "📦 Pedidos", "🛠️ Soporte"])

    with tab_products:
        st.caption(f"Total: {len(PRODUCTOS_DB)} productos")
        df_products = get_products_df()
        st.dataframe(
            df_products,
            use_container_width=True,
            hide_index=True,
            height=400,
        )

        # Filtros opcionales
        with st.expander("🔍 Filtrar por categoría"):
            categorias = df_products["Categoría"].unique().tolist()
            categoria_sel = st.selectbox("Categoría", ["Todas"] + categorias, key="cat_filter")
            if categoria_sel != "Todas":
                df_filtered = df_products[df_products["Categoría"] == categoria_sel]
                st.dataframe(df_filtered, use_container_width=True, hide_index=True)

    with tab_orders:
        st.caption(f"Total: {len(PEDIDOS_DB)} pedidos")
        df_orders = get_orders_df()
        st.dataframe(
            df_orders,
            use_container_width=True,
            hide_index=True,
            height=400,
        )

        # Estado de pedidos como métricas
        st.markdown("##### Estados")
        estados = df_orders["Estado"].value_counts()
        cols_estados = st.columns(len(estados))
        for i, (estado, count) in enumerate(estados.items()):
            with cols_estados[i]:
                st.metric(estado, count)

    with tab_support:
        st.caption(f"Total: {len(SOPORTE_TECNICO_DB)} temas")
        df_support = get_support_df()
        st.dataframe(
            df_support,
            use_container_width=True,
            hide_index=True,
            height=200,
        )

        # Mostrar detalle de FAQs
        with st.expander("📖 Ver FAQs detalladas"):
            for key, value in SOPORTE_TECNICO_DB.items():
                st.markdown(f"**{value['tema']}**")
                for faq in value.get("preguntas_frecuentes", []):
                    st.markdown(f"- _{faq['pregunta']}_")
                st.markdown("---")

# ---------------------------------------------------------
# Column 2: Chat Interface
# ---------------------------------------------------------
with col2:
    st.header("🛒 MELI E-commerce Agent")
    st.caption("Powered by AI · Tu asistente de compras inteligente")

    # Container para el chat con scroll
    chat_container = st.container()

    with chat_container:
        # Render chat history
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
                        st.caption(f"⏱️ {elapsed_time:.2f}s")

        # ---------------------------------------------------------
        # Chat input & request flow (streaming)
        # ---------------------------------------------------------
        if prompt:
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

                with st.spinner("Procesando..."):
                    try:
                        with requests.post(url, json=payload, stream=True) as resp:
                            if resp.status_code != 200:
                                error_msg = f"Error HTTP {resp.status_code}: {resp.text}"
                                st.error(error_msg)
                                logs.append(f"❌ {error_msg}")
                            else:
                                for line in resp.iter_lines(decode_unicode=True):
                                    if not line or not line.startswith("data: "):
                                        continue

                                    json_str = line[6:]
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
                                    if logs:
                                        with logs_placeholder.expander("🔧 Proceso del agente", expanded=True):
                                            st.code("\n".join(logs), language="text")

                                    if assistant_text:
                                        assistant_placeholder.markdown(assistant_text)

                    except requests.exceptions.ConnectionError:
                        error_msg = "❌ No se pudo conectar. ¿Está corriendo la API en localhost:8000?"
                        st.error(error_msg)
                        logs.append(error_msg)
                    except Exception as e:
                        error_msg = f"❌ Error: {e}"
                        st.error(error_msg)
                        logs.append(error_msg)

                elapsed_time = time.time() - start_time
                timer_placeholder.caption(f"⏱️ {elapsed_time:.2f}s")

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