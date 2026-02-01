# 🛒 MELI E-commerce Agent

Agente conversacional inteligente para consultas de ecommerce construido con LangChain, LangGraph, Anthropic Claude, FastAPI y Streamlit.

## 🎬 Demo

[![Demo del Agente](https://img.youtube.com/vi/zCbt4SMTuXY/maxresdefault.jpg)](https://www.youtube.com/watch?v=zCbt4SMTuXY)

> Haz clic en la imagen para ver la demostración completa de la aplicación.

## 📋 Descripción

Este proyecto implementa un agente conversacional capaz de manejar múltiples tipos de consultas en una plataforma de ecommerce:

- 🔍 **Búsqueda de productos** con filtros inteligentes
- ⚖️ **Comparación de productos** con análisis detallado
- 📦 **Consulta de pedidos** y tracking de envíos
- 🛠️ **Soporte técnico** especializado
- 💡 **Recomendaciones personalizadas**

## 🏗️ Arquitectura

El sistema utiliza un patrón de **Router con Agentes Especializados** coordinados por un clasificador de intenciones:

- **Clasificador**: Analiza la intención del usuario y extrae entidades relevantes usando Structured Output
- **Router**: Dirige el flujo hacia el agente especializado correspondiente
- **Agentes especializados**: Cada uno maneja un tipo específico de consulta con herramientas propias
- **Estado conversacional**: Mantiene el contexto de la conversación con LangGraph y MemorySaver

## 📁 Estructura del Proyecto

```
meli-assesment-agent-ecommerce/
├── dev/
│   ├── app/                            # Aplicación web
│   │   ├── data/                       # Bases de datos simuladas
│   │   │   ├── orders.py
│   │   │   ├── products.py
│   │   │   ├── support.py
│   │   │   └── users.py
│   │   ├── front/                      # Interfaz Streamlit
│   │   │   ├── .streamlit/
│   │   │   ├── assets/
│   │   │   └── app.py
│   │   ├── agent_ecommerce.py          # Lógica del agente
│   │   ├── api.py                      # API FastAPI
│   │   ├── prompts.py                  # Prompts del sistema
│   │   ├── tools.py                    # Herramientas del agente
│   │   └── test_api.ipynb
│   ├── notebook_solution/              # 📓 Solución del caso técnico
│   │   ├── data/
│   │   ├── agent_ecommerce.ipynb       # Notebook principal
│   │   ├── test_agent_ecommerce.ipynb  # Test del agente
│   │   ├── prompts.py
│   │   └── tools.py
│   └── .env                            # Variables de entorno
├── docs/
│   ├── diagrams/                       # Diagramas de arquitectura
│   │   ├── flow_diagram.mmd
│   │   ├── flow_diagram.svg
│   │   ├── sequence_diagram.mmd
│   │   └── sequence_diagram.svg
│   └── Informe Tecnico Agente Ecommerce.pdf
├── enunciado/
│   └── Prueba Tecnica Agentes IA Meli.pdf
├── requirements.txt
├── .gitignore
└── README.md
```

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone <repository-url>
cd meli-assesment-agent-ecommerce
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar variables de entorno

Crear un archivo `.env` en el directorio `dev/` con tu API key de Anthropic:

```bash
ANTHROPIC_API_KEY=tu_api_key_aqui
```

## 🎯 Ejecución

### Opción 1: Notebook de Solución

El **notebook principal con la solución del caso técnico** se encuentra en:

```
dev/notebook_solution/agent_ecommerce.ipynb
```

Para ejecutarlo:

```bash
cd dev/notebook_solution
jupyter notebook agent_ecommerce.ipynb
```

Este notebook contiene:
- ✅ Explicación paso a paso de la arquitectura
- ✅ Implementación completa con LangChain y LangGraph
- ✅ Ejemplos de uso con diferentes tipos de consultas
- ✅ Visualización del grafo de estados

### Opción 2: Aplicación Web Completa

#### Paso 1: Iniciar la API

```bash
cd dev/app
python api.py
```

La API estará disponible en: `http://localhost:8000`

#### Paso 2: Iniciar Streamlit

En otra terminal:

```bash
cd dev/app/front
streamlit run app.py
```

La interfaz se abrirá en: `http://localhost:8501`

## 💻 Ejemplos de Consultas

```
Búsqueda:
"Busco una laptop para gaming bajo $1000"

Comparación:
"Compara el MacBook Air M2 con el Dell XPS 15"

Pedidos:
"¿Cuál es el estado de mi pedido PED001?"

Soporte:
"¿Cómo puedo cuidar la batería de mi laptop?"

Recomendaciones:
"Soy user001, ¿qué me recomiendas comprar?"
```

## 📊 Datos Simulados

El sistema incluye datos de ejemplo en `data/`:

| Archivo | Contenido |
|---------|-----------|
| `products.py` | Catálogo de productos tecnológicos |
| `orders.py` | Pedidos con estados y tracking |
| `users.py` | Perfiles con preferencias |
| `support.py` | Base de conocimiento técnica |

## 🛠️ Tecnologías

- **LangChain** - Framework para aplicaciones con LLM
- **LangGraph** - Orquestación de agentes con grafo de estado
- **Anthropic Claude Sonnet 4** - Modelo de lenguaje
- **FastAPI** - API backend con streaming SSE
- **Streamlit** - Interfaz de usuario
- **Pydantic** - Validación y Structured Output

## 📄 Documentación

El **Informe Técnico** completo con el diseño, justificación de decisiones e implementación se encuentra en:

```
docs/Informe Tecnico Agente Ecommerce.pdf
```

Este documento incluye:
- Análisis del problema y desafíos
- Justificación de la arquitectura Router + Agentes Especializados
- Detalle de implementación de cada componente
- Diagramas de flujo y secuencia
- Descripción de la aplicación web

## 🔄 Flujo del Sistema

```
Usuario → Clasificador → Router → Agente Especializado → Tools → Respuesta
              │                          ↑                   │
              └──────────────────────────────────────────────┘
                         (ciclo tool → agente hasta completar)
```

## 📚 Referencias

- [LangChain Documentation](https://python.langchain.com/)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [Anthropic Claude API](https://docs.anthropic.com/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)

---

**Desarrollado por Sebastián José Herrera Monterrosa**