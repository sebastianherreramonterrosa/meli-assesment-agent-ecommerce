from typing import Dict, Any



USUARIOS_DB: Dict[str, Dict[str, Any]] = {
    "user001": {
        "id": "user001",
        "nombre": "Carlos García",
        "email": "carlos.garcia@email.com",
        "nivel": "Gold",
        "preferencias": {
            "categorias_favoritas": ["laptops", "gaming"],
            "marcas_preferidas": ["ASUS", "Logitech"],
            "rango_precio": {"min": 500, "max": 1500},
            "intereses": ["gaming", "alto rendimiento"],
        },
        "historial_compras": ["LAP001", "ACC001", "AUD001"],
    },
    "user002": {
        "id": "user002",
        "nombre": "María López",
        "email": "maria.lopez@email.com",
        "nivel": "Platinum",
        "preferencias": {
            "categorias_favoritas": ["smartphones", "audio"],
            "marcas_preferidas": ["Apple", "Sony"],
            "rango_precio": {"min": 200, "max": 2000},
            "intereses": ["premium", "diseño", "productividad"],
        },
        "historial_compras": ["PHO002", "LAP002", "AUD002"],
    },
    "user003": {
        "id": "user003",
        "nombre": "Pedro Martínez",
        "email": "pedro.martinez@email.com",
        "nivel": "Silver",
        "preferencias": {
            "categorias_favoritas": ["smartphones", "accesorios"],
            "marcas_preferidas": ["Xiaomi", "Samsung"],
            "rango_precio": {"min": 100, "max": 800},
            "intereses": ["económico", "buena cámara"],
        },
        "historial_compras": ["PHO003", "ACC007"],
    },
}

