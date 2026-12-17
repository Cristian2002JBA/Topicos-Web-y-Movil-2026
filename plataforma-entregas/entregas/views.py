import math
import socket
import uuid

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Pedido
from .reglas import elegir_medio

INSTANCIA = socket.gethostname()
MAX_DESTINO = 200

# shortcut: diccionario en RAM solo para demostrar la falla de estado con replicas en Etapa 5.
_pedidos_ram = {}


def _generar_folio() -> str:
    return uuid.uuid4().hex[:8].upper()


def _parsear_no_negativo(valor: str | None) -> float | None:
    if valor is None:
        return None
    try:
        num = float(valor)
    except ValueError:
        return None
    if not math.isfinite(num) or num < 0:
        return None
    return num


@require_GET
def hola(request):
    return HttpResponse("Plataforma de entregas activa.")


@require_GET
def estado(request):
    return JsonResponse({
        "servicio": "entregas",
        "version": 1,
        "medios_disponibles": ["camioneta", "moto", "bicicleta", "dron"],
        "atendido_por": INSTANCIA,
    })


@csrf_exempt
@require_POST
def registrar_pedido(request):
    destino = request.POST.get("destino", "sin destino").strip() or "sin destino"
    if len(destino) > MAX_DESTINO:
        return JsonResponse({"error": f"destino supera {MAX_DESTINO} caracteres"}, status=400)
    pedido = Pedido.objects.create(folio=_generar_folio(), destino=destino)
    return JsonResponse({"folio": pedido.folio, "registrado_por": INSTANCIA}, status=201)


@require_GET
def seguimiento(request, folio):
    pedido = Pedido.objects.filter(folio=folio).first()
    if pedido is None:
        return JsonResponse({"error": "pedido no encontrado", "atendido_por": INSTANCIA}, status=404)
    return JsonResponse({
        "folio": pedido.folio,
        "destino": pedido.destino,
        "estado": pedido.estado,
        "atendido_por": INSTANCIA,
    })


@csrf_exempt
@require_POST
def registrar_pedido_mal(request):
    folio = _generar_folio()
    _pedidos_ram[folio] = {
        "destino": request.POST.get("destino", "sin destino").strip()[:MAX_DESTINO] or "sin destino",
        "estado": "registrado",
    }
    return JsonResponse({"folio": folio, "registrado_por": INSTANCIA}, status=201)


@require_GET
def seguimiento_mal(request, folio):
    pedido = _pedidos_ram.get(folio)
    if pedido is None:
        return JsonResponse({"error": "pedido no encontrado", "atendido_por": INSTANCIA}, status=404)
    return JsonResponse({"folio": folio, **pedido, "atendido_por": INSTANCIA})


@require_GET
def cotizar(request):
    km = _parsear_no_negativo(request.GET.get("km"))
    kg = _parsear_no_negativo(request.GET.get("kg"))
    if km is None or kg is None:
        return JsonResponse({"error": "km y kg deben ser numeros finitos no negativos"}, status=400)
    decision = elegir_medio(km, kg)
    return JsonResponse({"km": km, "kg": kg, **decision})
