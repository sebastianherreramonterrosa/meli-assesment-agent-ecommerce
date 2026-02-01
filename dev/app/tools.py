# ============================================================================
# HERRAMIENTAS (TOOLS) DEL AGENTE
# ============================================================================
import json
from typing import List, Optional

from langchain_core.tools import tool

from data.orders import PEDIDOS_DB
from data.products import PRODUCTOS_DB
from data.support import SOPORTE_TECNICO_DB
from data.users import USUARIOS_DB

@tool
def buscar_productos(
    categoria: Optional[str] = None,
    subcategoria: Optional[str] = None,
    precio_max: Optional[float] = None,
    precio_min: Optional[float] = None,
    marca: Optional[str] = None,
    tags: Optional[List[str]] = None,
    query: Optional[str] = None,
) -> str:
    """
    Busca productos en el catálogo aplicando filtros.

    Args:
        categoria: Categoría del producto (laptops, smartphones, audio, etc.)
        subcategoria: Subcategoría específica (gaming, ultrabook, flagship, etc.)
        precio_max: Precio máximo en USD
        precio_min: Precio mínimo en USD
        marca: Marca del producto
        tags: Lista de etiquetas para filtrar
        query: Búsqueda por texto en nombre

    Returns:
        JSON con lista de productos que coinciden con los filtros
    """
    resultados = PRODUCTOS_DB.copy()

    if categoria:
        resultados = [p for p in resultados if p["categoria"].lower() == categoria.lower()]

    if subcategoria:
        resultados = [p for p in resultados if p.get("subcategoria", "").lower() == subcategoria.lower()]

    if precio_max is not None:
        resultados = [p for p in resultados if p["precio"] <= precio_max]

    if precio_min is not None:
        resultados = [p for p in resultados if p["precio"] >= precio_min]

    if marca:
        resultados = [p for p in resultados if p["marca"].lower() == marca.lower()]

    if tags:
        resultados = [p for p in resultados if any(t.lower() in [tag.lower() for tag in p["tags"]] for t in tags)]

    if query:
        query_lower = query.lower()
        resultados = [p for p in resultados if query_lower in p["nombre"].lower() or any(query_lower in tag.lower() for tag in p["tags"])]

    # Formatear resultados para respuesta
    if not resultados:
        return json.dumps({"encontrados": 0, "productos": [], "mensaje": "No se encontraron productos con los filtros especificados"})

    productos_simplificados = [
        {
            "id": p["id"],
            "nombre": p["nombre"],
            "precio": p["precio"],
            "precio_anterior": p.get("precio_anterior"),
            "marca": p["marca"],
            "rating": p["rating"],
            "stock": p["stock"],
            "tags": p["tags"][:3],
            "especificaciones_clave": {k: v for k, v in list(p["especificaciones"].items())[:4]},
        }
        for p in resultados[:10]
    ]  # Limitar a 10 resultados

    return json.dumps({"encontrados": len(resultados), "productos": productos_simplificados}, ensure_ascii=False)


@tool
def obtener_detalle_producto(producto_id: str) -> str:
    """
    Obtiene información detallada de un producto específico.

    Args:
        producto_id: ID único del producto (ej: LAP001, PHO002)

    Returns:
        JSON con toda la información del producto
    """
    producto = next((p for p in PRODUCTOS_DB if p["id"] == producto_id), None)

    if not producto:
        return json.dumps({"error": f"Producto {producto_id} no encontrado"})

    return json.dumps(producto, ensure_ascii=False)


@tool
def comparar_productos(producto_ids: List[str]) -> str:
    """
    Genera una comparación detallada entre productos.

    Args:
        producto_ids: Lista de IDs de productos a comparar (máximo 4)

    Returns:
        JSON con tabla comparativa de especificaciones y características
    """
    productos = [p for p in PRODUCTOS_DB if p["id"] in producto_ids[:4]]

    if len(productos) < 2:
        return json.dumps({"error": "Se necesitan al menos 2 productos válidos para comparar"})

    comparacion = {"productos_comparados": len(productos), "comparacion": []}

    for producto in productos:
        item = {
            "id": producto["id"],
            "nombre": producto["nombre"],
            "precio": producto["precio"],
            "precio_anterior": producto.get("precio_anterior"),
            "descuento": round((1 - producto["precio"] / producto["precio_anterior"]) * 100, 1) if producto.get("precio_anterior") else None,
            "marca": producto["marca"],
            "rating": producto["rating"],
            "num_reviews": producto["num_reviews"],
            "garantia_meses": producto["garantia_meses"],
            "especificaciones": producto["especificaciones"],
            "tags": producto["tags"],
            "en_stock": producto["stock"] > 0,
        }
        comparacion["comparacion"].append(item)

    return json.dumps(comparacion, ensure_ascii=False)


@tool
def consultar_pedido(pedido_id: Optional[str] = None, usuario_id: Optional[str] = None) -> str:
    """
    Consulta información de pedidos.

    Args:
        pedido_id: ID específico del pedido (ej: PED001)
        usuario_id: ID del usuario para obtener todos sus pedidos

    Returns:
        JSON con información del pedido o lista de pedidos
    """
    if pedido_id:
        pedido = PEDIDOS_DB.get(pedido_id)
        if not pedido:
            return json.dumps({"error": f"Pedido {pedido_id} no encontrado"})

        # Enriquecer con nombres de productos
        pedido_enriquecido = pedido.copy()
        productos_detalle = []
        for item in pedido["productos"]:
            producto = next((p for p in PRODUCTOS_DB if p["id"] == item["producto_id"]), None)
            productos_detalle.append({**item, "nombre": producto["nombre"] if producto else "Producto no encontrado"})
        pedido_enriquecido["productos"] = productos_detalle

        return json.dumps(pedido_enriquecido, ensure_ascii=False)

    if usuario_id:
        pedidos_usuario = [p for p in PEDIDOS_DB.values() if p["usuario_id"] == usuario_id]
        if not pedidos_usuario:
            return json.dumps({"error": f"No se encontraron pedidos para el usuario {usuario_id}"})

        # Resumen de pedidos
        resumen = [
            {
                "id": p["id"],
                "estado": p["estado"],
                "total": p["total"],
                "fecha_pedido": p["fecha_pedido"],
                "fecha_estimada_entrega": p.get("fecha_estimada_entrega"),
                "num_productos": len(p["productos"]),
            }
            for p in pedidos_usuario
        ]

        return json.dumps({"pedidos_encontrados": len(resumen), "pedidos": resumen}, ensure_ascii=False)

    return json.dumps({"error": "Debe proporcionar pedido_id o usuario_id"})


@tool
def obtener_tracking_pedido(pedido_id: str) -> str:
    """
    Obtiene información detallada de tracking de un pedido.

    Args:
        pedido_id: ID del pedido

    Returns:
        JSON con historial completo de tracking
    """
    pedido = PEDIDOS_DB.get(pedido_id)
    if not pedido:
        return json.dumps({"error": f"Pedido {pedido_id} no encontrado"})

    tracking = pedido.get("tracking")
    if not tracking:
        return json.dumps({"pedido_id": pedido_id, "estado": pedido["estado"], "mensaje": "El pedido aún no tiene información de tracking. Estado actual: " + pedido["estado"]})

    return json.dumps(
        {
            "pedido_id": pedido_id,
            "estado_actual": pedido["estado"],
            "numero_tracking": tracking["numero"],
            "transportista": tracking["transportista"],
            "fecha_estimada_entrega": pedido.get("fecha_estimada_entrega"),
            "historial": tracking["historial"],
        },
        ensure_ascii=False,
    )


@tool
def buscar_soporte_tecnico(tema: str, query: Optional[str] = None) -> str:
    """
    Busca información en la base de conocimiento de soporte técnico.

    Args:
        tema: Tema principal (compatibilidad_gpu, bateria_laptop, auriculares_bluetooth, garantia_devoluciones)
        query: Búsqueda específica dentro del tema

    Returns:
        JSON con información de soporte relevante
    """
    # Buscar por tema directo o por palabras clave
    tema_lower = tema.lower()

    # Mapeo de palabras clave a temas
    keyword_mapping = {
        "bateria": "bateria_laptop",
        "batería": "bateria_laptop",
        "carga": "bateria_laptop",
        "gpu": "compatibilidad_gpu",
        "tarjeta grafica": "compatibilidad_gpu",
        "gráfica": "compatibilidad_gpu",
        "bluetooth": "auriculares_bluetooth",
        "auriculares": "auriculares_bluetooth",
        "conectar": "auriculares_bluetooth",
        "devolucion": "garantia_devoluciones",
        "devolución": "garantia_devoluciones",
        "garantia": "garantia_devoluciones",
        "garantía": "garantia_devoluciones",
        "reembolso": "garantia_devoluciones",
    }

    # Encontrar el tema correcto
    tema_encontrado = None
    if tema_lower in SOPORTE_TECNICO_DB:
        tema_encontrado = tema_lower
    else:
        for keyword, mapped_tema in keyword_mapping.items():
            if keyword in tema_lower:
                tema_encontrado = mapped_tema
                break

    if not tema_encontrado:
        # Devolver todos los temas disponibles
        return json.dumps({"mensaje": "Tema no encontrado. Temas disponibles:", "temas": list(SOPORTE_TECNICO_DB.keys())})

    info = SOPORTE_TECNICO_DB[tema_encontrado]
    return json.dumps(info, ensure_ascii=False)


@tool
def obtener_perfil_usuario(usuario_id: str) -> str:
    """
    Obtiene el perfil completo de un usuario incluyendo preferencias.

    Args:
        usuario_id: ID del usuario (ej: user001)

    Returns:
        JSON con perfil, preferencias e historial del usuario
    """
    usuario = USUARIOS_DB.get(usuario_id)
    if not usuario:
        return json.dumps({"error": f"Usuario {usuario_id} no encontrado"})

    # Enriquecer historial de compras con nombres de productos
    historial_enriquecido = []
    for prod_id in usuario["historial_compras"]:
        producto = next((p for p in PRODUCTOS_DB if p["id"] == prod_id), None)
        if producto:
            historial_enriquecido.append({"id": prod_id, "nombre": producto["nombre"], "categoria": producto["categoria"]})

    perfil = {**usuario, "historial_compras_detalle": historial_enriquecido}

    return json.dumps(perfil, ensure_ascii=False)


@tool
def generar_recomendaciones(usuario_id: Optional[str] = None, producto_base_id: Optional[str] = None, categoria: Optional[str] = None, limite: int = 5) -> str:
    """
    Genera recomendaciones personalizadas de productos.

    Args:
        usuario_id: ID del usuario para personalización
        producto_base_id: ID de producto para recomendar similares/complementarios
        categoria: Categoría específica para filtrar
        limite: Número máximo de recomendaciones

    Returns:
        JSON con lista de productos recomendados y razones
    """
    recomendaciones = []
    razones = []

    if usuario_id and usuario_id in USUARIOS_DB:
        usuario = USUARIOS_DB[usuario_id]
        prefs = usuario["preferencias"]
        historial = usuario["historial_compras"]

        # Filtrar productos según preferencias
        candidatos = [p for p in PRODUCTOS_DB if p["id"] not in historial and prefs["rango_precio"]["min"] <= p["precio"] <= prefs["rango_precio"]["max"]]  # No recomendar productos ya comprados

        # Priorizar por categorías favoritas y marcas preferidas
        def score_producto(p):
            score = 0
            if p["categoria"] in prefs["categorias_favoritas"]:
                score += 3
            if p["marca"] in prefs["marcas_preferidas"]:
                score += 2
            if any(i in p["tags"] for i in prefs["intereses"]):
                score += 1
            score += p["rating"] / 5  # Bonus por rating
            return score

        candidatos.sort(key=score_producto, reverse=True)
        recomendaciones = candidatos[:limite]
        razones.append(f"Basado en tus preferencias: {prefs['intereses']}")
        razones.append(f"Marcas favoritas: {prefs['marcas_preferidas']}")

    elif producto_base_id:
        producto_base = next((p for p in PRODUCTOS_DB if p["id"] == producto_base_id), None)
        if producto_base:
            # Recomendar productos compatibles
            compatibles_ids = producto_base.get("compatible_con", [])
            compatibles = [p for p in PRODUCTOS_DB if p["id"] in compatibles_ids]

            # También recomendar productos de la misma categoría
            misma_categoria = [p for p in PRODUCTOS_DB if p["categoria"] == producto_base["categoria"] and p["id"] != producto_base_id and p["id"] not in compatibles_ids][:2]

            recomendaciones = compatibles + misma_categoria
            recomendaciones = recomendaciones[:limite]
            razones.append(f"Productos compatibles con {producto_base['nombre']}")

    else:
        # Recomendaciones generales: productos populares y en oferta
        candidatos = sorted(PRODUCTOS_DB, key=lambda p: (p.get("precio_anterior") is not None, p["rating"]), reverse=True)
        if categoria:
            candidatos = [p for p in candidatos if p["categoria"] == categoria]
        recomendaciones = candidatos[:limite]
        razones.append("Productos destacados y ofertas")

    # Formatear respuesta
    resultado = {
        "num_recomendaciones": len(recomendaciones),
        "razones": razones,
        "recomendaciones": [
            {
                "id": p["id"],
                "nombre": p["nombre"],
                "precio": p["precio"],
                "precio_anterior": p.get("precio_anterior"),
                "marca": p["marca"],
                "rating": p["rating"],
                "categoria": p["categoria"],
                "tags": p["tags"][:3],
            }
            for p in recomendaciones
        ],
    }

    return json.dumps(resultado, ensure_ascii=False)


# Lista de todas las herramientas
ALL_TOOLS = [buscar_productos, obtener_detalle_producto, comparar_productos, consultar_pedido, obtener_tracking_pedido, buscar_soporte_tecnico, obtener_perfil_usuario, generar_recomendaciones]

# Diccionario para acceso rápido
TOOLS_BY_NAME = {tool.name: tool for tool in ALL_TOOLS}