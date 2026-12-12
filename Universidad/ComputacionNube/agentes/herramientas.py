import json
from strands import tool

PEDIDOS = {
    "A100": {"cliente": "Laura", "estado": "pendiente", "total": 150.0, "fecha": "2024-06-01"},
    "A200": {"cliente": "Valentina", "estado": "en transito", "total": 1800.0, "fecha": "2024-01-01"},
    "A300": {"cliente": "Valentina", "estado": "entregado", "total": 550.0, "fecha": "2024-07-01"},
}

@tool

def consultar_pedido(pedido_id: str) -> str:
    pedido_id = pedido_id.strip().upper()
    if pedido_id not in PEDIDOS:    
        return f"Error: el pedido {pedido_id} no existe."
    return json.dumps({"pedido_id": pedido_id, **PEDIDOS[pedido_id]})

@tool
def calcular_reembolso(total: float, porcentaje: float) -> str:
    if total <= 0:
        raise ValueError("El total debe ser mayor que cero.")
    if not 0 <= porcentaje <= 100:
        raise ValueError("El porcentaje debe estar entre 0 y 100.")
    return f"{total * porcentaje / 100:.2f}"