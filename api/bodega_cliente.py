"""Pantalla cliente para intercambiar existencias y solicitudes entre bodegas."""
from django import forms
from django.shortcuts import render
from rest_framework.exceptions import APIException

from catalogo.models import Producto
from inventario.access import roles_permitidos
from warehouse.models import Replenishment

from .bodega_remota import catalogo_remoto, solicitar_remoto, stock_remoto


class StockForm(forms.Form):
    sku = forms.RegexField(r"^[A-Za-z0-9-]{1,40}$", max_length=40, label="SKU")


class RequestForm(StockForm):
    cantidad = forms.IntegerField(min_value=1, max_value=1_000_000)
    referencia = forms.RegexField(r"^[A-Za-z0-9_-]+$", max_length=80)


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
            catalogo = catalogo_remoto()
            context["catalogo"] = catalogo
            for producto in catalogo:
                if isinstance(producto["nombre"], str) and producto["nombre"]:
                    sugerencias.setdefault(producto["sku"], producto["nombre"])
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
            context["confirmacion"] = solicitar_remoto(payload)
    except APIException as error:
        status = error.status_code
        context["error"] = {
            400: "La bodega remota rechazó los datos o no encontró el SKU. Revisa la referencia y el producto.",
            401: "La bodega remota rechazó el inicio de sesión. Revisa la cuenta de integración en .env.",
            403: "La cuenta remota necesita permisos para este servicio.",
            502: "No se pudo completar la operación con la bodega remota. Revisa la URL, el servidor y las rutas.",
            503: "Revisa la URL y la cuenta de integración en el archivo .env.",
        }.get(status, "La bodega remota no pudo completar la operación.")

    return render(request, "inventario/bodega_externa.html", context, status=status)
