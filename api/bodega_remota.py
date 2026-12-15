"""Servicios acordados para el intercambio de productos entre las dos bodegas."""
from urllib.parse import urlencode

from rest_framework.exceptions import APIException

from .integration import PartnerUnavailable, partner_request


def _producto(data):
    if not isinstance(data, dict):
        raise PartnerUnavailable()
    sku = data.get("sku")
    stock = data.get("stock")
    if not isinstance(sku, str) or not sku.strip() or type(stock) is not int or stock < 0:
        raise PartnerUnavailable()
    return {"sku": sku.strip().upper(), "nombre": data.get("nombre"), "stock": stock,
            "precio": data.get("precio")}


def catalogo_remoto():
    result = partner_request("GET", "productos/")
    if not isinstance(result, list):
        raise PartnerUnavailable()
    return [_producto(row) for row in result]


def stock_remoto(sku):
    result = partner_request("GET", f"productos/stock/?{urlencode({'sku': sku})}", allow_missing=True)
    if result is None:
        return None
    product = _producto(result)
    if product["sku"] != sku:
        raise PartnerUnavailable()
    if not product["nombre"]:
        # Compatibilidad con una contraparte anterior que solo devuelve el nombre en el catálogo.
        try:
            product["nombre"] = next((row["nombre"] for row in catalogo_remoto() if row["sku"] == sku), None)
        except APIException:
            pass
    if not product["nombre"]:
        product["nombre"] = "Nombre no informado"
    return product


def solicitar_remoto(datos):
    result = partner_request("POST", "solicitudes-productos/", datos)
    if (not isinstance(result, dict) or type(result.get("id")) is not int or result["id"] < 1
            or result.get("referencia") != datos["referencia"] or not isinstance(result.get("estado"), str)):
        raise PartnerUnavailable()
    return result
