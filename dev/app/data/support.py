from typing import Dict, Any



SOPORTE_TECNICO_DB: Dict[str, Dict[str, Any]] = {
    "compatibilidad_gpu": {
        "tema": "Compatibilidad de GPU",
        "preguntas_frecuentes": [
            {
                "pregunta": "¿Qué GPU necesito para gaming en 1080p?",
                "respuesta": "Para gaming en 1080p a 60fps en calidad alta, recomendamos mínimo una RTX 3060 o equivalente. Para 144Hz, considera una RTX 3070 o superior.",
            },
            {
                "pregunta": "¿Es compatible la RTX 4070 con mi placa base?",
                "respuesta": "Las RTX 4070 requieren un slot PCIe x16 (compatible con PCIe 3.0 y 4.0). Verifica que tu fuente tenga conectores de 8 pines y al menos 650W.",
            },
        ],
        "requisitos": {"RTX 3060": {"fuente_minima": "550W", "pcie": "x16", "conectores": "1x 8-pin"}, "RTX 4070": {"fuente_minima": "650W", "pcie": "x16 4.0", "conectores": "1x 12VHPWR o 2x 8-pin"}},
    },
    "bateria_laptop": {
        "tema": "Cuidado de batería en laptops",
        "preguntas_frecuentes": [
            {
                "pregunta": "¿Cómo maximizar la vida útil de la batería?",
                "respuesta": "1) Mantén la carga entre 20-80% cuando sea posible. 2) Evita temperaturas extremas. 3) Usa el modo de ahorro de batería cuando no necesites máximo rendimiento. 4) Activa el limitador de carga al 80% si tu laptop lo permite.",
            },
            {
                "pregunta": "¿Puedo dejar mi laptop siempre conectada?",
                "respuesta": "Las laptops modernas tienen sistemas de protección, pero es recomendable usar funciones como el limitador de carga al 80% para prolongar la vida de la batería si planeas tenerla conectada constantemente.",
            },
        ],
    },
    "auriculares_bluetooth": {
        "tema": "Conexión de auriculares Bluetooth",
        "preguntas_frecuentes": [
            {
                "pregunta": "¿Por qué mis auriculares no se conectan?",
                "respuesta": "1) Asegúrate de que estén en modo emparejamiento (LED parpadeando). 2) Olvida el dispositivo en tu teléfono y vuelve a emparejar. 3) Reinicia los auriculares manteniéndolos en el estuche 30 segundos. 4) Verifica que el Bluetooth esté activado.",
            },
            {
                "pregunta": "¿Cómo activar el códec LDAC?",
                "respuesta": "En Android: Configuración > Opciones de desarrollador > Códec de audio Bluetooth > LDAC. En iOS, LDAC no está disponible; se usa AAC automáticamente.",
            },
        ],
        "codecs_compatibles": {"Sony WH-1000XM5": ["LDAC", "AAC", "SBC"], "AirPods Pro 2": ["AAC", "SBC"]},
    },
    "garantia_devoluciones": {
        "tema": "Garantía y Devoluciones",
        "politicas": {
            "periodo_devolucion": "30 días desde la entrega",
            "condiciones": "Producto sin uso, en empaque original con todos los accesorios",
            "garantia_extendida": "Disponible para productos seleccionados por 12-24 meses adicionales",
            "proceso": "Inicia en Mi Cuenta > Mis Pedidos > Solicitar devolución",
        },
        "preguntas_frecuentes": [
            {
                "pregunta": "¿Cómo solicito una devolución?",
                "respuesta": "Ingresa a Mi Cuenta > Mis Pedidos > Selecciona el pedido > Solicitar devolución. Tendrás 30 días desde la entrega para iniciar el proceso.",
            },
            {"pregunta": "¿Cuánto tarda el reembolso?", "respuesta": "Una vez recibido y verificado el producto, el reembolso se procesa en 3-5 días hábiles al método de pago original."},
        ],
    },
}