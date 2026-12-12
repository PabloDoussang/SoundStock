"""Pantalla cliente para intercambiar existencias y solicitudes entre bodegas."""
from urllib.parse import urlencode

from django import forms
from django.shortcuts import render
from rest_framework.exceptions import APIException

from catalogo.models import Producto
from inventario.access import roles_permitidos
from warehouse.models import Replenishment

from .integration import PartnerUnavailable, partner_request


class StockForm(forms.Form):
    sku = forms.RegexField(r"^[A-Za-z0-9-]{3,30}$", max_length=30, label="SKU")


class RequestForm(StockForm):
    cantidad = forms.IntegerField(min_value=1, max_value=1_000_000)
    referencia = forms.RegexField(r"^[A-Za-z0-9_-]+$", max_length=80)


def stock_remoto(sku):
    query = urlencode({"sku": sku})
    result = partner_request("GET", f"productos/stock/?{query}", allow_missing=True)
    if result is None:
        return None
    if (not isinstance(result, dict) or result.get("sku") != sku
            or type(result.get("stock")) is not int or result["stock"] < 0):
        raise PartnerUnavailable()
    nombre = result.get("nombre")
    if not isinstance(nombre, str) or not nombre.strip():
        # Las versiones anteriores entregan solo SKU y stock en esta ruta.
        nombre = ""
        try:
            catalogo = partner_request("GET", "productos/")
        except APIException:
            catalogo = []
        if isinstance(catalogo, list):
            for producto in catalogo:
                if isinstance(producto, dict) and producto.get("sku") == sku:
                    nombre = producto.get("nombre")
                    break
        if not isinstance(nombre, str) or not nombre.strip():
            nombre = "Nombre no informado"
    return {"nombre": nombre, "stock": result["stock"]}


@roles_permitidos("Administrador", "Operador")
def bodega_externa(request):
    action = request.POST.get("accion") if request.method == "POST" else request.GET.get("accion")
    stock_form = StockForm(request.GET if action == "stock" else None, auto_id="id_comparar_%s")
    stock_form.fields["sku"].widget.attrs.update({
        "list": "sugerencias-sku",
        "autocomplete": "off",
        "placeholder": "Ej. MP-GTR o guitarra",
    })
    request_form = RequestForm(request.POST if action == "solicitar" else None)
    sugerencias = dict(
        Producto.objects.filter(activo=True).order_by("codigo").values_list("codigo", "nombre")
    )
    context = {
        "stock_form": stock_form,
        "request_form": request_form,
        "sugerencias": sugerencias,
        "recibidas": Replenishment.objects.select_related("product", "client").order_by("-pk")[:30],
    }

    status = 200
    try:
        if request.method == "GET" and action == "catalogo":
            catalogo = partner_request("GET", "productos/")
            if not isinstance(catalogo, list):
                raise PartnerUnavailable()
            context["catalogo"] = catalogo
            for producto in catalogo:
                if not isinstance(producto, dict):
                    continue
                sku = producto.get("sku")
                nombre = producto.get("nombre")
                if isinstance(sku, str) and isinstance(nombre, str) and sku.strip() and nombre.strip():
                    sugerencias.setdefault(sku.strip().upper(), nombre)
        elif request.method == "GET" and action == "stock" and stock_form.is_valid():
            sku = stock_form.cleaned_data["sku"].upper()
            context["sku_consultado"] = sku
            context["producto_local"] = (
                Producto.objects.filter(codigo=sku, activo=True)
                .values("nombre", "stock").first()
            )
            context["producto_remoto"] = stock_remoto(sku)
            context["stock_remoto_consultado"] = True
        elif request.method == "POST" and action == "solicitar" and request_form.is_valid():
            payload = {**request_form.cleaned_data, "sku": request_form.cleaned_data["sku"].upper()}
            context["confirmacion"] = partner_request("POST", "solicitudes-productos/", payload)
    except APIException as error:
        status = error.status_code
        context["error"] = {
            400: "La bodega remota rechazó los datos o no encontró el SKU. Revisa la referencia y el producto.",
            401: "La bodega remota rechazó el inicio de sesión. Revisa la cuenta de integración en .env.",
            403: "La cuenta remota necesita el rol Sucursal API.",
            502: "No se pudo completar la operación con la bodega remota. Revisa la URL, el servidor y las rutas.",
            503: "Revisa PARTNER_BASE_URL, PARTNER_USERNAME y PARTNER_PASSWORD en .env y reinicia Django.",
        }.get(status, "La bodega remota no pudo completar la operación.")

    return render(request, "inventario/bodega_externa.html", context, status=status)
