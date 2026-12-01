"""
Capa de Acceso a Datos implementando el Patrón Repository (PoEAA).
Desacopla las vistas HTTP y los servicios de negocio respecto a las consultas
directas al ORM de Django (PaqueteServicio.objects / OrdenLavado.objects).
"""
import secrets
from decimal import Decimal
from django.db.models import Q, QuerySet
from .models import OrdenLavado, PaqueteServicio


PAQUETES_CATALOGO_INICIAL = [
    {
        'codigo': 'express',
        'nombre': 'Lavado Express Exterior',
        'descripcion': 'Enjuague a presión, espuma activa en carrocería y secado con microfibra.',
        'precio': Decimal('120.00'),
        'duracion_minutos': 20,
        'incluye_interior': False,
        'incluye_encerado': False,
    },
    {
        'codigo': 'basico',
        'nombre': 'Lavado Básico Interior y Exterior',
        'descripcion': (
            'Lavado exterior con espuma activa, aspirado general de asientos y alfombras, '
            'limpieza de tablero y cristales.'
        ),
        'precio': Decimal('220.00'),
        'duracion_minutos': 45,
        'incluye_interior': True,
        'incluye_encerado': False,
    },
    {
        'codigo': 'detallado_interior',
        'nombre': 'Detallado Interior y Sanitización Profunda',
        'descripcion': (
            'Lavado exterior completo más extracción profunda de pelo de mascota, '
            'desmanchado de tapicería, sanitización con vapor y acondicionamiento de plásticos.'
        ),
        'precio': Decimal('450.00'),
        'duracion_minutos': 75,
        'incluye_interior': True,
        'incluye_encerado': False,
    },
    {
        'codigo': 'premium_completo',
        'nombre': 'Paquete Premium Completo + Chasis y Encerado',
        'descripcion': (
            'Descontaminado de lodo extremo, lavado de chasis a presión, detallado interior '
            'profundo y encerado protector de carnauba de alto brillo.'
        ),
        'precio': Decimal('680.00'),
        'duracion_minutos': 110,
        'incluye_interior': True,
        'incluye_encerado': True,
    },
]


class CatalogoRepository:
    """
    Repositorio para gestionar el acceso al catálogo de PaqueteServicio.
    Centraliza búsquedas y garantiza que el catálogo base exista.
    """

    @staticmethod
    def asegurar_catalogo_base() -> None:
        """Si la tabla de paquetes está vacía, inserta los 4 paquetes oficiales."""
        if PaqueteServicio.objects.count() == 0:
            for datos in PAQUETES_CATALOGO_INICIAL:
                PaqueteServicio.objects.update_or_create(
                    codigo=datos['codigo'],
                    defaults=datos,
                )

    @staticmethod
    def listar_paquetes(query: str | None = None) -> QuerySet[PaqueteServicio]:
        """
        Retorna los paquetes del catálogo ordenados por precio.
        Si recibe `query` con texto, filtra por código, nombre o descripción.
        """
        CatalogoRepository.asegurar_catalogo_base()
        qs = PaqueteServicio.objects.all().order_by('precio')
        if query and query.strip():
            termino = query.strip()
            qs = qs.filter(
                Q(codigo__icontains=termino)
                | Q(nombre__icontains=termino)
                | Q(descripcion__icontains=termino)
            )
        return qs

    @staticmethod
    def filtrar_por_busqueda(query: str | None = None) -> QuerySet[PaqueteServicio]:
        """
        Filtra los paquetes del catálogo por coincidencia parcial en código,
        nombre o descripción (?q=texto).
        """
        return CatalogoRepository.listar_paquetes(query)

    @staticmethod
    def obtener_por_id(paquete_id: int) -> PaqueteServicio | None:
        """Busca un paquete por su llave primaria (ID)."""
        CatalogoRepository.asegurar_catalogo_base()
        return PaqueteServicio.objects.filter(pk=paquete_id).first()

    @staticmethod
    def obtener_por_codigo(codigo: str) -> PaqueteServicio | None:
        """Busca un paquete por su código único ('express', 'basico', etc.)."""
        CatalogoRepository.asegurar_catalogo_base()
        return PaqueteServicio.objects.filter(codigo=codigo.strip().lower()).first()


class OrdenLavadoRepository:
    """
    Repositorio para gestionar la persistencia y consulta de OrdenLavado.
    """

    @staticmethod
    def generar_folio_unico() -> str:
        """Genera un folio único con formato LAV-XXXXXX (6 caracteres hexadecimales)."""
        while True:
            sufijo = secrets.token_hex(3).upper()
            folio = f"LAV-{sufijo}"
            if not OrdenLavado.objects.filter(folio=folio).exists():
                return folio

    @staticmethod
    def crear_orden(
        nombre_cliente: str,
        placas: str,
        entradas: dict,
        recomendacion: dict,
        paquete_servicio: PaqueteServicio,
        folio_forzado: str | None = None,
    ) -> OrdenLavado:
        """
        Crea y persiste una OrdenLavado vinculada al PaqueteServicio recomendado.
        """
        folio = (
            folio_forzado.strip().upper()
            if folio_forzado
            else OrdenLavadoRepository.generar_folio_unico()
        )
        return OrdenLavado.objects.create(
            folio=folio,
            nombre_cliente=nombre_cliente.strip(),
            placas=placas.strip().upper(),
            tamano_vehiculo=int(entradas['tamano_vehiculo']),
            nivel_suciedad=int(entradas['nivel_suciedad']),
            dias_sin_lavar=int(entradas['dias_sin_lavar']),
            tiene_pelo_mascota=bool(entradas['tiene_pelo_mascota']),
            tiempo_disponible_min=int(entradas['tiempo_disponible_min']),
            paquete_predicho_modelo=recomendacion['prediccion_original_modelo'],
            paquete_final_recomendado=recomendacion['clase_recomendada'],
            confianza=float(recomendacion['confianza']),
            corregido_por_reglas=bool(recomendacion['corregido_por_reglas']),
            explicacion_regla=recomendacion['explicacion_regla'],
            ranking_alternativas=recomendacion['ranking_alternativas'],
            paquete_servicio=paquete_servicio,
        )

    @staticmethod
    def obtener_por_folio(folio: str) -> OrdenLavado | None:
        """Obtiene una orden por su folio (insensible a mayúsculas/minúsculas)."""
        if not folio:
            return None
        return (
            OrdenLavado.objects.select_related('paquete_servicio')
            .filter(folio__iexact=folio.strip())
            .first()
        )

    @staticmethod
    def listar_recientes(limite: int = 25) -> QuerySet[OrdenLavado]:
        """Lista las órdenes más recientes con su paquete precargado."""
        return OrdenLavado.objects.select_related('paquete_servicio').all()[:limite]

