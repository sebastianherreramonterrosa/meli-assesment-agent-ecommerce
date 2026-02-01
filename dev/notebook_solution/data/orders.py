from datetime import datetime, timedelta
from typing import Dict, Any



# Fechas de referencia
hoy = datetime.now()

PEDIDOS_DB: Dict[str, Dict[str, Any]] = {
    "PED001": {
        "id": "PED001",
        "usuario_id": "user001",
        "productos": [{"producto_id": "LAP003", "cantidad": 1, "precio_unitario": 1299.99}, {"producto_id": "ACC002", "cantidad": 1, "precio_unitario": 159.99}],
        "total": 1459.98,
        "estado": "En tránsito",
        "fecha_pedido": (hoy - timedelta(days=3)).strftime("%Y-%m-%d"),
        "fecha_estimada_entrega": (hoy + timedelta(days=2)).strftime("%Y-%m-%d"),
        "direccion_envio": "Calle Principal 123, Ciudad, CP 12345",
        "metodo_envio": "Express",
        "tracking": {
            "numero": "TRK789456123",
            "transportista": "FedEx",
            "historial": [
                {"fecha": (hoy - timedelta(days=3)).strftime("%Y-%m-%d %H:%M"), "estado": "Pedido recibido", "ubicacion": "Centro de distribución"},
                {"fecha": (hoy - timedelta(days=2)).strftime("%Y-%m-%d %H:%M"), "estado": "En preparación", "ubicacion": "Almacén central"},
                {"fecha": (hoy - timedelta(days=1)).strftime("%Y-%m-%d %H:%M"), "estado": "Despachado", "ubicacion": "En camino a tu ciudad"},
                {"fecha": hoy.strftime("%Y-%m-%d %H:%M"), "estado": "En tránsito local", "ubicacion": "Centro de distribución local"},
            ],
        },
    },
    "PED002": {
        "id": "PED002",
        "usuario_id": "user002",
        "productos": [{"producto_id": "AUD001", "cantidad": 1, "precio_unitario": 349.99}],
        "total": 349.99,
        "estado": "Entregado",
        "fecha_pedido": (hoy - timedelta(days=10)).strftime("%Y-%m-%d"),
        "fecha_entrega": (hoy - timedelta(days=5)).strftime("%Y-%m-%d"),
        "direccion_envio": "Av. Central 456, Ciudad, CP 54321",
        "metodo_envio": "Estándar",
        "tracking": {
            "numero": "TRK123456789",
            "transportista": "DHL",
            "historial": [
                {"fecha": (hoy - timedelta(days=10)).strftime("%Y-%m-%d %H:%M"), "estado": "Pedido recibido", "ubicacion": "Centro de distribución"},
                {"fecha": (hoy - timedelta(days=8)).strftime("%Y-%m-%d %H:%M"), "estado": "Despachado", "ubicacion": "Almacén central"},
                {"fecha": (hoy - timedelta(days=5)).strftime("%Y-%m-%d %H:%M"), "estado": "Entregado", "ubicacion": "Domicilio del cliente"},
            ],
        },
    },
    "PED003": {
        "id": "PED003",
        "usuario_id": "user001",
        "productos": [{"producto_id": "PHO001", "cantidad": 1, "precio_unitario": 1199.99}, {"producto_id": "ACC007", "cantidad": 2, "precio_unitario": 49.99}],
        "total": 1299.97,
        "estado": "Procesando",
        "fecha_pedido": hoy.strftime("%Y-%m-%d"),
        "fecha_estimada_entrega": (hoy + timedelta(days=5)).strftime("%Y-%m-%d"),
        "direccion_envio": "Calle Principal 123, Ciudad, CP 12345",
        "metodo_envio": "Estándar",
        "tracking": None,
    },
    "PED004": {
        "id": "PED004",
        "usuario_id": "user003",
        "productos": [{"producto_id": "MON001", "cantidad": 1, "precio_unitario": 449.99}],
        "total": 449.99,
        "estado": "Pendiente de pago",
        "fecha_pedido": (hoy - timedelta(days=1)).strftime("%Y-%m-%d"),
        "fecha_estimada_entrega": None,
        "direccion_envio": "Boulevard Norte 789, Ciudad, CP 67890",
        "metodo_envio": "Estándar",
        "tracking": None,
    },
}