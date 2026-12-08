# Documentación de Entregables y Análisis de Patrones de Diseño
> **Proyecto 1 (Individual) — Dominio: Autolavado**  
> *Arquitectura Monolítica Modular en Django + SQLite + Machine Learning (`scikit-learn`/`joblib`) + Reglas de Negocio (`Strategy`) + Cliente Móvil Multiplataforma en Flutter (`MVC`).*

---

## 1. Párrafo Comparativo del Dominio (Entregable 6)

Mientras que el sistema visto en el ejemplo de clase se enfoca en el dominio de **logística y mensajería urbana** —donde el modelo clasificador evalúa variables de envío (como peso del paquete, distancia en kilómetros, urgencia y clima) para recomendar un **medio de transporte** (`bicicleta`, `moto`, `dron` o `camioneta`)—, el presente proyecto adapta y traslada esa misma arquitectura híbrida de **Machine Learning + Reglas de Negocio Pos-Predicción** al dominio operativo de un **Autolavado Inteligente**. En nuestro sistema, la decisión consiste en recomendar y asignar el **Paquete de Servicio óptimo del catálogo** (`express`, `basico`, `detallado_interior` o `premium_completo`) para el vehículo de un cliente al momento de registrar su orden de servicio con folio único (`LAV-XXXXXX`). Para lograrlo, el modelo `RandomForestClassifier` serializado en `ml/recomendador_autolavado.joblib` procesa cinco variables de entrada del vehículo y del cliente: el tamaño de la unidad (`tamano_vehiculo` de 1 Compacto a 4 Pickup/Van), el grado de suciedad (`nivel_suciedad` en escala de 1 a 5), la antigüedad desde el último servicio (`dias_sin_lavar`), la presencia de pelo de mascota en tapicería (`tiene_pelo_mascota`) y el tiempo de espera disponible del cliente en minutos (`tiempo_disponible_min`). De igual forma que en el ejemplo de clase ciertas restricciones físicas impedían usar un dron o una bicicleta aunque el modelo estadístico los sugiriera, en nuestro autolavado las **reglas operativas pos-predicción** aseguran que jamás se asigne un lavado interior cuando el cliente dispone de menos de 30 minutos (`ReglaTiempoLimiteStrategy`), que nunca se ofrezca un aspirado básico insuficiente cuando existe pelo de mascota incrustado y hay tiempo suficiente (`ReglaPeloMascotaStrategy`), y que toda SUV o Pickup con lodo extremo y holgura de horario reciba lavado de chasis y descontaminado (`ReglaLodoPesadoPickupStrategy`).

| Dimensión Arquitectónica | Ejemplo de Clase (Mensajería / Envíos) | Proyecto 1 Individual (Dominio: Autolavado) |
| :--- | :--- | :--- |
| **Objetivo del Recomendador** | Recomendar el medio de transporte óptimo para un envío. | Recomendar el **Paquete de Servicio** óptimo para lavar el vehículo. |
| **Clases de Salida** | `bicicleta`, `moto`, `dron`, `camioneta`. | `express`, `basico`, `detallado_interior`, `premium_completo`. |
| **Variables de Entrada (Features)** | Peso, distancia, urgencia, fragilidad, clima. | `tamano_vehiculo` (1–4), `nivel_suciedad` (1–5), `dias_sin_lavar`, `tiene_pelo_mascota`, `tiempo_disponible_min`. |
| **Modelo Estadístico** | Clasificador `scikit-learn` en `.joblib` (`predict_proba`). | `RandomForestClassifier` entrenado con 800 registros en `ml/recomendador_autolavado.joblib`. |
| **Reglas Pos-Predicción** | Restricciones de peso máximo en dron, lluvia o distancia límite. | `ReglaTiempoLimiteStrategy` (<30 min), `ReglaPeloMascotaStrategy` (pelo + >=60 min), `ReglaLodoPesadoPickupStrategy` (SUV/Pickup + lodo 5 + >=100 min). |
| **Trazabilidad y Folio** | Registro de guía de envío vinculada al vehículo asignado. | Registro de `OrdenLavado` con folio único `LAV-XXXXXX` vinculada a `PaqueteServicio` en `db.sqlite3`. |

---

## 2. Casos Demostrativos de Corrección por Reglas Pos-Predicción (Entregable 5)

El diseño del sistema separa deliberadamente la **inferencia probabilística** (lo que el vehículo necesita físicamente según patrones históricos aprendidos por el `RandomForestClassifier`) de las **restricciones operativas duras** del establecimiento (evaluadas secuencialmente mediante el patrón `Strategy`). A continuación se documentan paso a paso **dos casos de prueba completos** (más un tercer caso adicional) que demuestran cómo las reglas corrigen al modelo y dejan trazabilidad explícita en el contrato JSON.

### Caso Demostrativo 1: Restricción Operativa de Tiempo (`ReglaTiempoLimiteStrategy`)
- **Contexto del caso (Folio de semilla `LAV-8F3A12`):**  
  El cliente **Juan Pérez** (placas `ABC-123-A`) acude al autolavado en una **SUV (`tamano_vehiculo = 3`)** después de una ruta por terracería con **lodo extremo (`nivel_suciedad = 5`)** y **`dias_sin_lavar = 35`**, sin pelo de mascota (`tiene_pelo_mascota = false`), pero indica en recepción que tiene una junta urgente y **solo puede esperar `tiempo_disponible_min = 20` minutos**.
- **Paso 1 — Inferencia del Modelo `.joblib` (`predict_proba`):**  
  `RecomendadorAutolavadoService` construye el `DataFrame` con las 5 características y consulta `modelo.predict_proba()`. Debido a que una SUV de tamaño 3 con nivel de suciedad 5 y 35 días sin lavar presenta una altísima correlación histórica con el servicio más exhaustivo, el `RandomForestClassifier` arroja como clase ganadora:
  - `prediccion_original_modelo`: **`"premium_completo"`** con una confianza superior al **98%** (`confianza = 0.9844`, valor real devuelto por la API para el folio `LAV-8F3A12`).
- **Paso 2 — Evaluación de la Cadena `Strategy`:**  
  El servicio pasa la entrada y la clase `"premium_completo"` por las estrategias registradas:
  1. Se ejecuta `ReglaTiempoLimiteStrategy.evaluar(entrada, "premium_completo")`.
  2. La estrategia verifica la condición: `tiempo_disponible_min (20) < 30` y `clase_actual ("premium_completo") != "express"`.
  3. Dado que el paquete `premium_completo` requiere **110 minutos** (y cualquier paquete con interior requiere al menos 45 minutos), es físicamente imposible realizarlo en 20 minutos. La estrategia interviene, sustituye la clase por **`"express"`** (que dura exactamente 20 minutos), activa la bandera `corregido_por_reglas = true` y genera la explicación auditable:  
     *"Regla de tiempo aplicada: el cliente solo dispone de 20 min (menor a 30 min), por lo que se cambió 'premium_completo' a 'express'."*
  4. Las siguientes estrategias (`ReglaPeloMascotaStrategy` y `ReglaLodoPesadoPickupStrategy`) se evalúan, pero como sus precondiciones de tiempo (`>= 60` y `>= 100` min respectivamente) no se cumplen, respetan la corrección a `"express"`.
- **Paso 3 — Persistencia y Respuesta JSON:**  
  `OrdenLavadoRepository` vincula la orden al registro `PaqueteServicio(codigo="express", precio=120.00, duracion_minutos=20)` y almacena en SQLite tanto `paquete_predicho_modelo = "premium_completo"` como `paquete_final_recomendado = "express"`, permitiendo que la app Flutter muestre simultáneamente la predicción original tachada, la recomendación final y el banner de alerta explicativo.

### Caso Demostrativo 2: Escalamiento por Pelo de Mascota (`ReglaPeloMascotaStrategy`)
- **Contexto del caso (Folio de semilla `LAV-4C9B21`):**  
  La clienta **María Fernanda Gómez** (placas `JKL-789-B`) lleva un **Sedán (`tamano_vehiculo = 2`)** con **suciedad urbana ligera (`nivel_suciedad = 2`)** y **`dias_sin_lavar = 10`**, pero transportó a su perro el fin de semana (**`tiene_pelo_mascota = true`**) y cuenta con **`tiempo_disponible_min = 75` minutos**.
- **Paso 1 — Inferencia del Modelo `.joblib` (`predict_proba`):**  
  Como el vehículo es un Sedán con poca suciedad exterior (nivel 2) y pocos días sin lavar (10 días), el puntaje de intensidad general es moderado y el `RandomForestClassifier` predice como primera opción **`"basico"`** (`prediccion_original_modelo = "basico"`).
- **Paso 2 — Evaluación de la Cadena `Strategy`:**  
  1. `ReglaTiempoLimiteStrategy`: No aplica porque `tiempo_disponible_min = 75` no es menor a 30.
  2. `ReglaPeloMascotaStrategy`: Verifica que `tiene_pelo_mascota == True`, `tiempo_disponible_min (75) >= 60` y `clase_actual ("basico") in ("express", "basico")`. Operativamente, el aspirado estándar del paquete básico (45 min) no logra extraer el pelo de mascota incrustado en las fibras de los asientos y alfombras; se requiere cepillado electrostático y extracción profunda incluidos en `detallado_interior` (75 min). Por ello, la estrategia corrige la decisión de **`"basico"`** a **`"detallado_interior"`**, marca `corregido_por_reglas = true` y documenta:  
     *"Regla de pelo de mascota aplicada: se detectó pelo de mascota en tapicería y el cliente dispone de 75 min (>= 60 min), por lo que se cambió 'basico' a 'detallado_interior' (el aspirado básico no retira pelo incrustado)."*
  3. `ReglaLodoPesadoPickupStrategy`: No aplica porque `tamano_vehiculo = 2` y `nivel_suciedad = 2`.

### Caso Demostrativo 3 (Adicional): Lodo Extremo en Pickup (`ReglaLodoPesadoPickupStrategy`)
- **Contexto del caso (Folio de semilla `LAV-7D2E90`):**  
  El cliente **Roberto Hernández** (placas `TRK-554-Z`) ingresa una **Pickup (`tamano_vehiculo = 4`)** con **lodo extremo (`nivel_suciedad = 5`)**, **`dias_sin_lavar = 12`**, sin pelo de mascota (`tiene_pelo_mascota = false`) y **`tiempo_disponible_min = 120` minutos**.
- **Resultado:**  
  Debido a que tiene pocos días sin lavar (`12` días), el modelo `RandomForestClassifier` predice inicialmente **`"detallado_interior"`**. Sin embargo, al ejecutarse `ReglaLodoPesadoPickupStrategy`, detecta que se trata de un vehículo pesado (`tamano_vehiculo >= 3`) con lodo nivel `5` y tiempo suficiente (`120 >= 100` min), corrigiendo la recomendación a **`"premium_completo"`** para garantizar el lavado de chasis a presión y descontaminado de carrocería.

---

## 3. Análisis de Patrones de Diseño en los Archivos del Proyecto (Entregable 4)

La arquitectura del **Proyecto 1** fue diseñada evitando el antipatrón de *"espagueti en vistas"* (donde las funciones HTTP validan formularios, ejecutan modelos de IA, evalúan decenas de `if/elif` con números mágicos y consultan directamente la base de datos SQL). En su lugar, se implementaron cuatro patrones arquitectónicos y de diseño fundamentales distribuidos entre el backend en Django y el frontend en Flutter, preparando una base limpia para evolucionar hacia un asistente inteligente (Proyecto 2) y una arquitectura distribuida (Proyecto 3).

---

### 3.1 Patrón Strategy (GoF) en `autolavado_backend/lavados/reglas.py` y `recommender_service.py`

#### Problema que resuelve frente a múltiples `if/elif` rígidos
En una implementación ingenua, después de invocar `modelo.predict_proba()`, el desarrollador suele escribir dentro de la vista o del servicio una cascada monolítica de condicionales (`if tiempo < 30 and clase != 'express': ... elif pelo_mascota and tiempo >= 60: ... elif tamano >= 3 and suciedad == 5: ...`). Ese enfoque viola frontalmente el **Principio de Responsabilidad Única (SRP)** y el **Principio Abierto/Cerrado (OCP)**: cada vez que el negocio del autolavado agrega una promoción de temporada, una restricción por lluvia o un quinto paquete de servicio (por ejemplo, *Pulido Cerámico*), hay que abrir y modificar el método central de predicción, arriesgando romper las reglas existentes y dificultando las pruebas unitarias aisladas.

#### Cómo está implementado en nuestro código real
En `autolavado_backend/lavados/reglas.py` se definió la interfaz abstracta `ReglaLavadoStrategy(ABC)` con el contrato uniforme:
```python
def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
```
A partir de esta interfaz se implementaron tres estrategias concretas e independientes:
1. **`ReglaTiempoLimiteStrategy`**: Encapsula exclusivamente la política de restricción de horario (`tiempo_disponible_min < 30`).
2. **`ReglaPeloMascotaStrategy`**: Encapsula la política de higiene profunda de tapicería cuando `tiene_pelo_mascota == True` y `tiempo_disponible_min >= 60`.
3. **`ReglaLodoPesadoPickupStrategy`**: Encapsula la política técnica de lavado de chasis y descontaminado para unidades grandes (`tamano_vehiculo >= 3` y `nivel_suciedad == 5` con `tiempo_disponible_min >= 100`).

La clase `RecomendadorAutolavadoService` actúa como el **Contexto (Context)** del patrón Strategy: mantiene una lista inyectable `self.strategies: list[ReglaLavadoStrategy]` y, tras obtener la predicción estadística del archivo `ml/recomendador_autolavado.joblib` (cargado mediante caché singleton en `_artefacto_cache`), itera polimórficamente sobre cada estrategia sin conocer sus detalles internos. Así, en `lavados/tests.py` (`StrategyRulesTestCase`), cada regla se prueba unitariamente en milisegundos sin siquiera levantar la base de datos ni el modelo RandomForest.

---

### 3.2 Patrón Repository (PoEAA) en `autolavado_backend/lavados/repositories.py`

#### Problema que resuelve: Desacoplamiento entre vistas HTTP y el ORM de Django
Cuando las vistas HTTP (`views.py`) invocan directamente `PaqueteServicio.objects.filter(Q(nombre__icontains=q) | ...)` o `OrdenLavado.objects.create(...)`, la capa de presentación/transporte HTTP queda estrechamente acoplada al esquema relacional y a la sintaxis específica del ORM de Django. Si cambia la forma de generar el folio, si se agrega precarga de relaciones (`select_related`) o si en el **Proyecto 3** las órdenes pasan a almacenarse en un microservicio externo o motor documental, habría que reescribir todas las vistas.

#### Cómo está implementado en nuestro código real
En `autolavado_backend/lavados/repositories.py` se implementaron dos repositorios que simulan colecciones de dominio en memoria:
1. **`CatalogoRepository`**:
   - Expone métodos semánticos del dominio: `listar_paquetes()`, `filtrar_por_busqueda(query)`, `obtener_por_id(paquete_id)` y `obtener_por_codigo(codigo)`.
   - Encapsula la consulta compuesta con objetos `Q(codigo__icontains=termino) | Q(nombre__icontains=termino) | Q(descripcion__icontains=termino)` para soportar el parámetro `?q=` de la API REST.
   - Incorpora auto-aprovisionamiento seguro (`asegurar_catalogo_base()`), garantizando que los 4 paquetes oficiales estén siempre disponibles en SQLite.
2. **`OrdenLavadoRepository`**:
   - Encapsula el algoritmo criptográfico de generación de folios únicos `generar_folio_unico()` en formato `LAV-XXXXXX` verificando colisiones en base de datos antes de insertar.
   - Centraliza la creación transaccional en `crear_orden(...)` y optimiza las lecturas en `obtener_por_folio(folio)` y `listar_recientes()` mediante `select_related('paquete_servicio')`, evitando el problema de rendimiento de consultas *N+1* al serializar `paquete_detalle`.

Gracias a esto, en `lavados/views.py` no existe **ni una sola importación** de `PaqueteServicio` ni de `OrdenLavado`; las vistas únicamente se comunican con `CatalogoRepository` y `OrdenLavadoRepository`.

---

### 3.3 Patrón Front Controller (PoEAA) en `config/urls.py`, `lavados/urls.py` y `lavados/views.py`

#### Problema que resuelve: Centralización de entrada y despacho HTTP
A diferencia del antipatrón *Page Controller* (donde cada archivo o script físico en el servidor atiende una URL distinta duplicando validaciones de cabeceras, CORS y serialización), el patrón **Front Controller** establece un punto único de contacto para todas las solicitudes HTTP entrantes.

#### Cómo está implementado en nuestro código real
En nuestra arquitectura Django, el Front Controller opera en tres niveles coordinados:
1. **Pipeline de Entrada y Políticas Transversales (`config/middleware.py` y `config/settings.py`)**:  
   Antes de que cualquier petición llegue a una vista de negocio, atraviesa `OpenCorsMiddleware` (implementación del patrón *Intercepting Filter*). Este filtro intercepta globalmente las peticiones preflight `OPTIONS` y añade las cabeceras `Access-Control-Allow-Origin: *`, permitiendo que Flutter Web, Desktop o Android consuman la API sin ensuciar la lógica del dominio con cabeceras HTTP.
2. **Despachador Raíz (`config/urls.py`) y Sub-despachador de Dominio (`lavados/urls.py`)**:  
   `config/urls.py` recibe el 100% del tráfico entrante y delega el prefijo `/api/` hacia `lavados/urls.py`, el cual mapea limpiamente las rutas semánticas (`catalogo/`, `catalogo/<int:pk>/`, `recomendar/`, `ordenes/<str:folio>/`) hacia su controlador específico.
3. **Controladores de Acción (`lavados/views.py`)**:  
   Cada función en `views.py` (`catalogo_list_view`, `catalogo_detail_view`, `recomendar_y_crear_orden_view`, `orden_por_folio_view`) se limita estrictamente a:
   - Validar el método HTTP (`@require_http_methods`) y la sintaxis/rango de los parámetros de entrada JSON.
   - Delegar el cálculo de negocio a `RecomendadorAutolavadoService` y la persistencia a `CatalogoRepository` / `OrdenLavadoRepository`.
   - Devolver una respuesta `JsonResponse` estandarizada con el código de estado HTTP semántico (`200 OK`, `201 Created`, `400 Bad Request` o `404 Not Found`).

---

### 3.4 Arquitectura MVC y Manejo de Estado en Flutter (`lib/models/`, `lib/services/`, `lib/controllers/` y `lib/views/`)

#### Problema que resuelve: Separación entre serialización JSON, consumo HTTP y UI reactiva
Un error frecuente en aplicaciones móviles universitarias es colocar llamadas `http.post(...)`, `jsonDecode(...)`, reglas de negocio y widgets visuales dentro de un mismo archivo gigante de pantalla (`StatefulWidget`), provocando aplicaciones frágiles que bloquean el hilo gráfico o duplican reglas del servidor en el teléfono.

#### Cómo está implementado en nuestro código real
El proyecto `autolavado_app/` aplica una separación modular estricta:
1. **Modelos Inmutables (`lib/models/paquete_servicio.dart` y `lib/models/orden_lavado.dart`)**:  
   Representan estructuras de datos puras (`PaqueteServicio`, `OrdenLavado`, `EntradasVehiculo`, `DetalleRecomendacion`, `AlternativaRanking`) con constructores `factory ...fromJson()` y métodos `toJson()`. No contienen código de interfaz ni llamadas de red.
2. **Servicio de Red Configurable (`lib/services/api_client.dart`)**:  
   Encapsula toda la comunicación HTTP con el monolito Django. Permite **modificar la URL base en tiempo de ejecución desde la interfaz gráfica** (`updateBaseUrl`), aplica *timeouts* explícitos de 12 segundos (`timeoutDuration`) y transforma errores de socket, HTTP 404/400 o desconexiones en instancias legibles de `ApiException`. Cumple de forma estricta la regla de oro arquitectónica: **la app móvil solo consume JSON y jamás ejecuta modelos ni reglas de negocio localmente**.
3. **Controlador Reactivo (`lib/controllers/autolavado_controller.dart`)**:  
   Extiende `ChangeNotifier` para coordinar los casos de uso de la aplicación (`cargarCatalogo`, `solicitarRecomendacion`, `buscarPorFolio`). Administra las banderas de estado de carga (`cargandoCatalogo`, `enviandoRecomendacion`, `buscandoFolio`) y los mensajes de error, notificando a las vistas mediante `notifyListeners()`.
4. **Vistas Desacopladas con `StatefulWidget` (`lib/views/`)**:  
   - `catalogo_view.dart`: Gestiona el `TextEditingController` de la barra de búsqueda (`?q=`), escucha al controlador con `ListenableBuilder`, muestra `CircularProgressIndicator` durante la carga y despliega la hoja modal de detalle del paquete.
   - `formulario_recomendacion_view.dart`: Gestiona el estado efímero de los controles del formulario (selector segmentado de tamaño `1–4`, `Slider` de suciedad `1–5`, campos numéricos y `SwitchListTile` de pelo de mascota) y navega hacia `ResultadoConfirmacionView` tras recibir el código HTTP 201.
   - `resultado_confirmacion_view.dart` y `consulta_folio_view.dart`: Reutilizan el componente visual `TarjetaDetalleOrdenWidget` para presentar el folio `LAV-XXXXXX`, el porcentaje de confianza (`confianza * 100`), el banner comparativo de corrección por reglas (`prediccion_original_modelo` vs. `clase_recomendada` + `explicacion_regla`) y las barras de progreso `LinearProgressIndicator` del `ranking_alternativas`.


---

## 4. Proyecto 2: Asistente Inteligente para el Comprador

### 4.1 Enfoque del Asistente y Regla Crítica de Arquitectura
El Asistente Inteligente integrado en el monolito Django (`autolavado_backend/`) y la app Flutter (`autolavado_app/`) resuelve la orientación conversacional del cliente sin duplicar ni suplantar la lógica de decisión del Proyecto 1. Su funcionamiento se divide en dos capas:

1. **Clasificación de intenciones con NLP ligero (`ml/train_assistant.py`):** Utiliza un `Pipeline` de `scikit-learn` compuesto por `TfidfVectorizer` (unigramas y bigramas con normalización de folios `LAV-XXXXXX` al token `<folio>`) y `LogisticRegression`, entrenado fuera del ciclo HTTP y serializado en `ml/modelo_asistente.joblib`.
2. **Consulta a datos vivos en SQLite:** Una vez identificada la intención (`saludo_ayuda`, `consulta_folio`, `consulta_catalogo`, `explicar_recomendacion`, `solicitar_recomendacion` o `fuera_de_dominio`), el backend consulta en tiempo real a `CatalogoRepository` y `OrdenLavadoRepository` para responder con precios, duraciones y folios reales.

**Por qué el asistente no inventa la decisión del recomendador:** El recomendador del Proyecto 1 requiere exactamente las 5 variables estructuradas del vehículo (`tamano_vehiculo`, `nivel_suciedad`, `dias_sin_lavar`, `tiene_pelo_mascota`, `tiempo_disponible_min`) para ejecutar `RandomForestClassifier` y las 3 reglas `Strategy`. Si el chatbot intentara adivinar un paquete a partir de texto libre incompleto, podría sugerir un servicio inviable (por ejemplo, un lavado interior cuando el cliente solo tiene 20 minutos) o saltarse el registro de la orden en SQLite. Por ello, ante la intención `solicitar_recomendacion`, el asistente responde devolviendo `accion_sugerida: "recomendar"` y remite al usuario al flujo oficial (`POST /api/recomendar/`).

### 4.2 Análisis de Patrones Actualizado

#### Patrón Adapter (`AsistenteRespuestaAdapter` en `autolavado_backend/lavados/assistant_service.py`)
El clasificador TF-IDF + LogisticRegression únicamente produce dos salidas crudas: una etiqueta de intención (`str`) y un arreglo de probabilidades (`predict_proba`), mientras que `CatalogoRepository` y `OrdenLavadoRepository` devuelven entidades del ORM (`PaqueteServicio`, `OrdenLavado`). Ninguna de esas interfaces coincide con el contrato uniforme que espera la vista de chat en Flutter. `AsistenteRespuestaAdapter` actúa como adaptador entre ambos mundos: normaliza el umbral de confianza (`< 0.35` pasa a `fuera_de_dominio`), consulta los repositorios cuando corresponde y entrega siempre el mismo esquema JSON (`intencion`, `confianza`, `respuesta`, `folio_consultado`, `accion_sugerida`, `datos_relacionados`).

#### Separación Cliente / Servidor de los Modelos `.joblib`
Tanto `ml/recomendador_autolavado.joblib` (Proyecto 1) como `ml/modelo_asistente.joblib` (Proyecto 2) residen exclusivamente en `autolavado_backend/ml/` y se cargan una sola vez en memoria mediante caché singleton (`_artefacto_cache`) en el servidor Django. La aplicación Flutter no empaqueta modelos estadísticos, no vectoriza texto ni evalúa reglas localmente; actúa únicamente como cliente JSON.

#### Cambios en Cliente vs. Backend
- **Backend (`lavados/assistant_service.py`, `lavados/views.py`, `lavados/urls.py`, `config/settings.py`):** Se añadió el entrenamiento offline en `ml/train_assistant.py`, la carga singleton del modelo de intenciones, el adaptador hacia repositorios vivos y el nuevo endpoint `POST /api/asistente/` dentro del mismo Front Controller (`/api/`).
- **Cliente Flutter (`lib/models/mensaje_asistente.dart`, `lib/services/api_client.dart`, `lib/controllers/autolavado_controller.dart`, `lib/views/chat_asistente_view.dart`, `lib/views/home_view.dart`):** Se añadió el método `enviarMensajeAsistente(String mensaje)` con manejo de timeouts y errores de red, la lista reactiva de burbujas de chat con indicador discreto de intención y confianza, y botones de navegación directa que cambian de pestaña en `HomeView` cuando `accion_sugerida` es `"recomendar"`, `"catalogo"` o `"consulta_folio"`.

#### Diferencia de Responsabilidad entre Servicios

| Aspecto | `RecomendadorAutolavadoService` (`lavados/recommender_service.py`) | `AsistenteAutolavadoService` (`lavados/assistant_service.py`) |
| :--- | :--- | :--- |
| **Propósito** | Decidir el paquete óptimo de lavado y respaldar la creación de una `OrdenLavado`. | Orientar al comprador en lenguaje natural, consultar catálogo/folios y explicar resultados. |
| **Entrada** | 5 variables numéricas/booleanas estructuradas del vehículo. | Texto libre en español (`{"mensaje": "..."}`). |
| **Modelo `.joblib`** | `ml/recomendador_autolavado.joblib` (`RandomForestClassifier`). | `ml/modelo_asistente.joblib` (`TfidfVectorizer` + `LogisticRegression`). |
| **Patrón Principal** | **Strategy** (`ReglaLavadoStrategy` con 3 reglas operativas pos-predicción). | **Adapter** (`AsistenteRespuestaAdapter` hacia el contrato JSON del chat). |
| **Efecto en SQLite** | Genera folio único `LAV-XXXXXX` y persiste una nueva `OrdenLavado`. | Solo lectura sobre `CatalogoRepository` y `OrdenLavadoRepository`; nunca inventa órdenes ni paquetes. |
