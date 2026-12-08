"""
Script reproducible de entrenamiento del clasificador de intenciones (.joblib)
para el Asistente Inteligente del Comprador (Proyecto 2 — Dominio: Autolavado).

Entrena un Pipeline de scikit-learn (TfidfVectorizer + LogisticRegression) sobre un
dataset propio y balanceado en español con 6 intenciones (144 ejemplos, 24 por clase):
    1. saludo_ayuda
    2. consulta_folio
    3. consulta_catalogo
    4. explicar_recomendacion
    5. solicitar_recomendacion
    6. fuera_de_dominio

Guarda el artefacto serializado en:
    ml/modelo_asistente.joblib
con las llaves: 'pipeline', 'clases', 'version' y 'accuracy_test'.
"""
from pathlib import Path
import re
import unicodedata
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ASSISTANT_VERSION = '1.0.0'
DEFAULT_ASSISTANT_JOBLIB_PATH = Path(__file__).resolve().parent / 'modelo_asistente.joblib'
FOLIO_REGEX = re.compile(r'\bLAV-[A-Za-z0-9]{6}\b', re.IGNORECASE)


def extraer_folio(texto: str) -> str | None:
    """Extrae el primer folio con formato LAV-XXXXXX encontrado en el texto."""
    if not texto:
        return None
    coincidencia = FOLIO_REGEX.search(texto)
    return coincidencia.group(0).upper() if coincidencia else None


def normalizar_texto(texto: str) -> str:
    """
    Normaliza un mensaje en español antes de vectorizarlo:
    - Sustituye cualquier folio LAV-XXXXXX por el token <folio>.
    - Pasa a minúsculas y elimina tildes/diacríticos para homogeneizar la entrada.
    """
    if not texto:
        return ''
    con_token_folio = FOLIO_REGEX.sub(' <folio> ', texto)
    sin_tildes = ''.join(
        c for c in unicodedata.normalize('NFKD', con_token_folio.lower())
        if not unicodedata.combining(c)
    )
    return re.sub(r'\s+', ' ', sin_tildes).strip()


DATASET_ENTRENAMIENTO: list[tuple[str, str]] = [
    # 1. saludo_ayuda (24 ejemplos)
    ('hola', 'saludo_ayuda'),
    ('hola buenos dias', 'saludo_ayuda'),
    ('buenos dias asistente', 'saludo_ayuda'),
    ('buenas tardes', 'saludo_ayuda'),
    ('hola buenas tardes', 'saludo_ayuda'),
    ('buenas noches', 'saludo_ayuda'),
    ('hola que tal', 'saludo_ayuda'),
    ('saludos', 'saludo_ayuda'),
    ('hola asistente necesito ayuda', 'saludo_ayuda'),
    ('ayuda por favor', 'saludo_ayuda'),
    ('que puedes hacer por mi', 'saludo_ayuda'),
    ('que cosas puedes hacer', 'saludo_ayuda'),
    ('en que me puedes ayudar', 'saludo_ayuda'),
    ('como me puedes ayudar', 'saludo_ayuda'),
    ('en que me puedes orientar', 'saludo_ayuda'),
    ('cuales son tus funciones', 'saludo_ayuda'),
    ('para que sirves', 'saludo_ayuda'),
    ('como funciona este chat', 'saludo_ayuda'),
    ('como funciona el asistente', 'saludo_ayuda'),
    ('que consultas puedo hacerte', 'saludo_ayuda'),
    ('buen dia quien eres', 'saludo_ayuda'),
    ('hola quien eres y que haces', 'saludo_ayuda'),
    ('necesito orientacion inicial', 'saludo_ayuda'),
    ('menu de ayuda', 'saludo_ayuda'),

    # 2. consulta_folio (24 ejemplos)
    ('quiero revisar mi folio LAV-8F3A12', 'consulta_folio'),
    ('revisar el folio LAV-4C9B21', 'consulta_folio'),
    ('puedes consultar el folio LAV-7D2E90', 'consulta_folio'),
    ('consultar folio LAV-1A2B3C', 'consulta_folio'),
    ('cual es el estado de la orden LAV-8F3A12', 'consulta_folio'),
    ('estado de mi orden LAV-9F8E7D', 'consulta_folio'),
    ('seguimiento de mi pedido LAV-1234AB', 'consulta_folio'),
    ('como va mi orden LAV-55AA11', 'consulta_folio'),
    ('ver los detalles del folio LAV-8F3A12', 'consulta_folio'),
    ('buscar orden con folio LAV-33CC44', 'consulta_folio'),
    ('me das el estatus de la orden LAV-AB12CD', 'consulta_folio'),
    ('estatus del folio LAV-00FF99', 'consulta_folio'),
    ('checar orden LAV-77EE22', 'consulta_folio'),
    ('verifica si existe el folio LAV-000000', 'consulta_folio'),
    ('que paquete quedo en el folio LAV-8F3A12', 'consulta_folio'),
    ('tengo un folio de servicio LAV-4C9B21', 'consulta_folio'),
    ('donde consulto el estado de mi orden', 'consulta_folio'),
    ('como reviso mi folio de lavado', 'consulta_folio'),
    ('quiero dar seguimiento a mi folio', 'consulta_folio'),
    ('quiero revisar el estatus de mi folio', 'consulta_folio'),
    ('puedes buscar mi ticket por folio', 'consulta_folio'),
    ('necesito checar mi numero de orden', 'consulta_folio'),
    ('ver informacion de mi folio registrado', 'consulta_folio'),
    ('seguimiento de orden por numero de folio', 'consulta_folio'),

    # 3. consulta_catalogo (24 ejemplos)
    ('que paquetes de lavado tienen disponibles', 'consulta_catalogo'),
    ('muestrame el catalogo de paquetes', 'consulta_catalogo'),
    ('ver el catalogo de servicios', 'consulta_catalogo'),
    ('cuales son los precios del autolavado', 'consulta_catalogo'),
    ('dime los precios y duracion de los paquetes', 'consulta_catalogo'),
    ('lista de paquetes precios y duracion', 'consulta_catalogo'),
    ('cuanto cuesta el lavado express', 'consulta_catalogo'),
    ('precio y duracion del lavado express', 'consulta_catalogo'),
    ('cuanto vale el paquete basico', 'consulta_catalogo'),
    ('cuanto cuesta el paquete basico interior', 'consulta_catalogo'),
    ('cuanto tarda el paquete premium completo', 'consulta_catalogo'),
    ('duracion del paquete premium completo', 'consulta_catalogo'),
    ('que incluye el detallado interior', 'consulta_catalogo'),
    ('que incluye el paquete detallado interior', 'consulta_catalogo'),
    ('tienen servicio para pelo de mascota', 'consulta_catalogo'),
    ('que paquete incluye pelo de mascota', 'consulta_catalogo'),
    ('que paquetes incluyen encerado y chasis', 'consulta_catalogo'),
    ('cuales servicios incluyen limpieza interior', 'consulta_catalogo'),
    ('cuantos minutos dura el lavado basico', 'consulta_catalogo'),
    ('diferencia entre paquete express y basico', 'consulta_catalogo'),
    ('cual es el servicio mas barato y rapido', 'consulta_catalogo'),
    ('cuanto sale lavar interior y exterior', 'consulta_catalogo'),
    ('tienen sanitizacion profunda para tapiceria', 'consulta_catalogo'),
    ('que incluye cada paquete del catalogo', 'consulta_catalogo'),

    # 4. explicar_recomendacion (24 ejemplos)
    ('por que me salio express si mi camioneta tenia lodo', 'explicar_recomendacion'),
    ('por que me salio express en lugar de premium', 'explicar_recomendacion'),
    ('por que me recomendo detallado interior', 'explicar_recomendacion'),
    ('por que cambio a detallado interior mi resultado', 'explicar_recomendacion'),
    ('que significa corregido por reglas', 'explicar_recomendacion'),
    ('que quiere decir corregido por reglas en mi orden', 'explicar_recomendacion'),
    ('por que cambiaron la prediccion del modelo', 'explicar_recomendacion'),
    ('explicame el resultado de mi recomendacion', 'explicar_recomendacion'),
    ('como funciona la confianza del modelo', 'explicar_recomendacion'),
    ('que significa la confianza del modelo', 'explicar_recomendacion'),
    ('por que me asignaron express en el folio LAV-8F3A12', 'explicar_recomendacion'),
    ('explicame la regla aplicada en LAV-4C9B21', 'explicar_recomendacion'),
    ('explica por que el folio LAV-7D2E90 fue corregido', 'explicar_recomendacion'),
    ('por que no me dieron premium si tenia suciedad 5', 'explicar_recomendacion'),
    ('como decide el recomendador que paquete darme', 'explicar_recomendacion'),
    ('que hace la regla de tiempo limite', 'explicar_recomendacion'),
    ('como funciona la regla de pelo de mascota', 'explicar_recomendacion'),
    ('cuando se aplica la regla de lodo pesado', 'explicar_recomendacion'),
    ('que es el ranking de alternativas en el resultado', 'explicar_recomendacion'),
    ('no entiendo por que me salio otro paquete', 'explicar_recomendacion'),
    ('por que bajo de premium completo a express', 'explicar_recomendacion'),
    ('que significa prediccion original del modelo', 'explicar_recomendacion'),
    ('como influye mi tiempo disponible en la recomendacion', 'explicar_recomendacion'),
    ('razon por la que se corrigio mi orden', 'explicar_recomendacion'),

    # 5. solicitar_recomendacion (24 ejemplos)
    ('que paquete me recomiendas para mi carro', 'solicitar_recomendacion'),
    ('que lavado me recomiendas para mi auto', 'solicitar_recomendacion'),
    ('necesito que me recomiendes un lavado para mi suv', 'solicitar_recomendacion'),
    ('necesito una recomendacion para mi camioneta', 'solicitar_recomendacion'),
    ('cual paquete debo elegir para mi camioneta', 'solicitar_recomendacion'),
    ('cual lavado me conviene para mi pickup', 'solicitar_recomendacion'),
    ('recomiendame un servicio para mi coche por favor', 'solicitar_recomendacion'),
    ('recomiendame un paquete de lavado para mi vehiculo', 'solicitar_recomendacion'),
    ('mi coche tiene mucho lodo cual paquete elijo', 'solicitar_recomendacion'),
    ('tengo una pickup muy sucia que lavado me conviene', 'solicitar_recomendacion'),
    ('tengo un sedan con pelo de perro cual paquete es mejor', 'solicitar_recomendacion'),
    ('quiero hacer una orden y no se que paquete escoger', 'solicitar_recomendacion'),
    ('calcula que lavado le toca a mi auto', 'solicitar_recomendacion'),
    ('puedes recomendarme un paquete segun mi suciedad', 'solicitar_recomendacion'),
    ('quiero registrar una nueva orden de lavado', 'solicitar_recomendacion'),
    ('como genero una nueva orden de lavado', 'solicitar_recomendacion'),
    ('evalua mi vehiculo para saber que paquete elegir', 'solicitar_recomendacion'),
    ('tengo 20 minutos y mi auto lleva un mes sin lavar que recomiendas', 'solicitar_recomendacion'),
    ('cual lavado es mejor para mi compacto', 'solicitar_recomendacion'),
    ('quiero usar el recomendador para mi coche', 'solicitar_recomendacion'),
    ('donde pido una recomendacion de paquete', 'solicitar_recomendacion'),
    ('me urge lavar mi auto cual me sugieres', 'solicitar_recomendacion'),
    ('quiero cotizar y generar un folio para lavar mi carro', 'solicitar_recomendacion'),
    ('ayuda para seleccionar el paquete optimo para mi vehiculo', 'solicitar_recomendacion'),

    # 6. fuera_de_dominio (24 ejemplos — subtemas agrupados y sin palabras de otras clases)
    ('como va a estar el clima hoy', 'fuera_de_dominio'),
    ('va a llover manana segun el pronostico del clima', 'fuera_de_dominio'),
    ('cual es la temperatura del clima esta semana', 'fuera_de_dominio'),
    ('pronostico del clima y lluvia para el fin de semana', 'fuera_de_dominio'),
    ('dame una receta de cocina para tacos al pastor', 'fuera_de_dominio'),
    ('como se prepara un pastel de chocolate casero', 'fuera_de_dominio'),
    ('receta facil de pasta italiana con salsa', 'fuera_de_dominio'),
    ('ingredientes para cocinar chilaquiles rojos', 'fuera_de_dominio'),
    ('quien gano el partido de futbol ayer', 'fuera_de_dominio'),
    ('a que hora juega la seleccion mexicana de futbol', 'fuera_de_dominio'),
    ('tabla de posiciones del torneo de futbol', 'fuera_de_dominio'),
    ('resultados deportivos de la liga de futbol', 'fuera_de_dominio'),
    ('resuelve esta ecuacion cuadratica de matematicas', 'fuera_de_dominio'),
    ('cuanto es 254 multiplicado por 18 en matematicas', 'fuera_de_dominio'),
    ('explica la revolucion francesa para mi tarea de historia', 'fuera_de_dominio'),
    ('resumen de historia universal para la tarea escolar', 'fuera_de_dominio'),
    ('cual es la capital de francia y alemania', 'fuera_de_dominio'),
    ('dime quien escribio don quijote de la mancha', 'fuera_de_dominio'),
    ('cuales son los planetas del sistema solar', 'fuera_de_dominio'),
    ('cual es el precio del dolar hoy en bancos', 'fuera_de_dominio'),
    ('cuentame un chiste gracioso de pepito', 'fuera_de_dominio'),
    ('dime un chiste corto para reir', 'fuera_de_dominio'),
    ('estrenos de peliculas de ciencia ficcion en cine', 'fuera_de_dominio'),
    ('noticias de politica internacional y economia', 'fuera_de_dominio'),
]


def entrenar_y_guardar_asistente(output_path: Path | None = None) -> dict:
    """
    Entrena un Pipeline (TfidfVectorizer + LogisticRegression) con division
    estratificada, imprime metricas en consola y serializa el modelo en .joblib.
    """
    ruta_destino = Path(output_path) if output_path else DEFAULT_ASSISTANT_JOBLIB_PATH
    ruta_destino.parent.mkdir(parents=True, exist_ok=True)

    textos_normalizados = [normalizar_texto(texto) for texto, _ in DATASET_ENTRENAMIENTO]
    etiquetas = [etiqueta for _, etiqueta in DATASET_ENTRENAMIENTO]

    X_train, X_test, y_train, y_test = train_test_split(
        textos_normalizados,
        etiquetas,
        test_size=0.25,
        random_state=42,
        stratify=etiquetas,
    )

    pipeline = Pipeline([
        (
            'tfidf',
            TfidfVectorizer(
                ngram_range=(1, 2),
                sublinear_tf=True,
                token_pattern=r'(?u)(?:<folio>|\b\w\w+\b)',
            ),
        ),
        (
            'clf',
            LogisticRegression(
                C=6.0,
                max_iter=1000,
                random_state=42,
            ),
        ),
    ])

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)
    accuracy_test = float(accuracy_score(y_test, y_pred))

    print(f'[ML Asistente] Dataset total: {len(DATASET_ENTRENAMIENTO)} ejemplos (6 intenciones).')
    print(f'[ML Asistente] Exactitud en prueba (accuracy_test): {accuracy_test:.4f}')
    print(f'[ML Asistente] Reporte de clasificacion:\n{classification_report(y_test, y_pred)}')

    # Reentrenar sobre todo el dataset para maxima cobertura en produccion local,
    # preservando la metrica honesta medida en el split de prueba.
    pipeline.fit(textos_normalizados, etiquetas)

    artefacto = {
        'pipeline': pipeline,
        'clases': [str(c) for c in pipeline.classes_],
        'version': ASSISTANT_VERSION,
        'accuracy_test': round(accuracy_test, 4),
    }

    joblib.dump(artefacto, ruta_destino)
    print(f'[ML Asistente] Modelo guardado exitosamente en: {ruta_destino}')
    return artefacto


if __name__ == '__main__':
    entrenar_y_guardar_asistente()
