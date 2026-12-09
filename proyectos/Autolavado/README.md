# Sistema Inteligente de Autolavado — Proyectos 1 y 2 (Individual)

Sistema integral de **Catálogo de Paquetes de Lavado**, **Recomendador Híbrido (Machine Learning `.joblib` + Reglas de Negocio con Patrón Strategy)**, **Registro/Consulta de Órdenes con Folio Único (`LAV-XXXXXX`)** y **Asistente Inteligente para el Comprador (Proyecto 2 con NLP TF-IDF + Regresión Logística y Patrón Adapter)**.

Construido bajo una arquitectura monolítica modular en **Django + SQLite (`db.sqlite3`) + scikit-learn** consumida mediante **API REST JSON** por una aplicación multiplataforma en **Flutter (MVC)**.

---

## Estructura del Repositorio

```text
proyectos/Autolavado/
├── README.md                           # Guía de instalación, ejecución y pruebas con curl
├── ENTREGABLES_Y_PATRONES.md           # Entregables Proyecto 1 y Proyecto 2 (Patrones GoF/PoEAA)
├── package.json                        # Dependencias de Playwright E2E
├── playwright.config.ts                # Configuración de Playwright (testDir: ./e2e)
├── e2e/                                # Pruebas End-to-End y capturas de evidencia
│   ├── autolavado.spec.ts              # Suite API REST + Flutter Web (4 pruebas)
│   └── evidencias/                     # 8 capturas PNG generadas por Playwright
├── autolavado_backend/                 # Monolito Django + SQLite + ML (.joblib)
│   ├── manage.py
│   ├── requirements.txt
│   ├── db.sqlite3                      # Base de datos relacional SQLite
│   ├── config/                         # Configuración global y Front Controller raíz
│   │   ├── settings.py
│   │   ├── middleware.py               # OpenCorsMiddleware (Intercepting Filter para CORS)
│   │   ├── urls.py                     # Front Controller principal (/api/ -> lavados.urls)
│   │   ├── wsgi.py
│   │   └── asgi.py
│   ├── ml/                             # Pipelines de Machine Learning
│   │   ├── train_model.py              # Entrenamiento del Recomendador (Proyecto 1)
│   │   ├── recomendador_autolavado.joblib  # Modelo RandomForestClassifier
│   │   ├── train_assistant.py          # Entrenamiento del Asistente NLP (Proyecto 2)
│   │   └── modelo_asistente.joblib     # Pipeline TfidfVectorizer + LogisticRegression
│   └── lavados/                        # Aplicación de dominio de Autolavado
│       ├── models.py                   # PaqueteServicio y OrdenLavado
│       ├── repositories.py             # Patrón Repository (CatalogoRepository, OrdenLavadoRepository)
│       ├── reglas.py                   # Patrón Strategy (3 reglas operativas pos-predicción)
│       ├── recommender_service.py      # Orquestador del recomendador + Caché Singleton .joblib
│       ├── assistant_service.py        # Patrón Adapter (AsistenteRespuestaAdapter) + AsistenteAutolavadoService
│       ├── views.py                    # Vistas REST JSON (/api/catalogo/, /api/recomendar/, /api/ordenes/, /api/asistente/)
│       ├── urls.py                     # Despacho de rutas de la API
│       ├── seed.py                     # Script poblador de los 4 paquetes y 3 órdenes demostrativas
│       ├── tests.py                    # Pruebas unitarias y de integración (Proyecto 1 + Proyecto 2)
│       └── management/commands/
│           └── seed_catalogo.py        # Comando: python manage.py seed_catalogo
└── autolavado_app/                     # Aplicación Móvil / Multiplataforma en Flutter (MVC)
    ├── pubspec.yaml
    └── lib/
        ├── main.dart                   # Punto de entrada de la aplicación
        ├── models/                     # Capa Modelo (Serialización JSON pura)
        │   ├── paquete_servicio.dart
        │   ├── orden_lavado.dart
        │   └── mensaje_asistente.dart
        ├── services/                   # Cliente HTTP con URL editable en tiempo de ejecución y timeouts
        │   └── api_client.dart
        ├── controllers/                # Coordinador de estado MVC (ChangeNotifier)
        │   └── autolavado_controller.dart
        └── views/                      # Capa Vista (StatefulWidget + ListenableBuilder)
            ├── home_view.dart
            ├── catalogo_view.dart
            ├── formulario_recomendacion_view.dart
            ├── resultado_confirmacion_view.dart
            ├── consulta_folio_view.dart
            └── chat_asistente_view.dart
```

---

## 1. Instrucciones Paso a Paso — Backend (Django + ML + SQLite)

### Paso 1.1: Ubicarse en la carpeta del backend e instalar dependencias
```powershell
cd autolavado_backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### Paso 1.2: Entrenar / Regenerar los modelos de Machine Learning (`.joblib`)
1. **Modelo Recomendador (Proyecto 1):** Genera un dataset sintético reproducible de **800 registros** (`seed=42`), entrena el `RandomForestClassifier` y guarda `ml/recomendador_autolavado.joblib`:
```powershell
python ml/train_model.py
```

2. **Modelo Asistente Inteligente (Proyecto 2):** Entrena el `Pipeline` (`TfidfVectorizer` + `LogisticRegression`) con un dataset balanceado en español de **144 ejemplos** (6 intenciones), imprime `accuracy` y `classification_report`, y guarda `ml/modelo_asistente.joblib`:
```powershell
python ml/train_assistant.py
```

### Paso 1.3: Ejecutar las migraciones en SQLite (`db.sqlite3`)
```powershell
python manage.py migrate
```

### Paso 1.4: Poblar el catálogo inicial y las órdenes de demostración (Seed)
Inserta los 4 paquetes oficiales (`express`, `basico`, `detallado_interior`, `premium_completo`) y registra 3 órdenes de ejemplo (incluyendo el folio `LAV-8F3A12`):
```powershell
python manage.py seed_catalogo
```
*(Alternativamente puedes ejecutar `python -m lavados.seed`).*

### Paso 1.5: Ejecutar las pruebas automatizadas del backend
```powershell
python manage.py test
```

### Paso 1.6: Levantar el servidor de desarrollo de Django
```powershell
python manage.py runserver 0.0.0.0:8000
```
El servidor quedará escuchando en `http://127.0.0.1:8000` (y accesible desde el emulador Android en `http://10.0.2.2:8000`).

---

## 2. Instrucciones Paso a Paso — Aplicación Móvil (Flutter)

En una nueva terminal, entra a la carpeta `autolavado_app/`:

```powershell
cd autolavado_app
flutter pub get
flutter run
```

### Configuración de Red en Tiempo de Ejecución:
- En la barra superior (`AppBar`) de la app Flutter encontrarás el botón de red (**icono de conector Ethernet**).
- Al pulsarlo puedes cambiar en tiempo de ejecución la URL base sin recompilar la app:
  - **Escritorio / Web / iOS Simulator:** `http://127.0.0.1:8000`
  - **Emulador Android:** `http://10.0.2.2:8000`
  - **Dispositivo físico en red local:** `http://<TU_IP_LOCAL>:8000`

### Preparar y compilar para Móvil (Android APK):
Si aún no tienes la carpeta `android/` generada en `autolavado_app/`:

```powershell
cd autolavado_app
.\preparar_android.ps1
```

Este script crea el proyecto Android (`flutter create --platforms=android .`), habilita `android.permission.INTERNET` y `android:usesCleartextTraffic="true"` para conectarse por HTTP al Gateway (`:8000`), y te deja listo el proyecto para:
- Instalar directo por USB/Emulador: `flutter run`
- Compilar APK local: `flutter build apk --release`
- Descargar el APK compilado automáticamente desde el artefacto `autolavado-android-apk` en **GitHub Actions** (si no tienes Android SDK instalado en tu PC).

---

## 3. Comandos `curl` de Prueba para Todos los Endpoints

### 3.1 Listar todos los paquetes del catálogo (`GET /api/catalogo/`)
```bash
curl -X GET "http://127.0.0.1:8000/api/catalogo/" -H "Accept: application/json"
```

### 3.2 Filtrar paquetes del catálogo por búsqueda (`GET /api/catalogo/?q=texto`)
```bash
curl -X GET "http://127.0.0.1:8000/api/catalogo/?q=interior" -H "Accept: application/json"
```

### 3.3 Consultar el detalle de un paquete por ID (`GET /api/catalogo/<id>/`)
```bash
curl -X GET "http://127.0.0.1:8000/api/catalogo/1/" -H "Accept: application/json"
```

### 3.4 Recomendar paquete y crear orden — Caso 1: `ReglaTiempoLimiteStrategy` (`POST /api/recomendar/`)
El modelo `RandomForestClassifier` predice `premium_completo` por tratarse de una SUV (`tamano_vehiculo=3`) con lodo extremo (`nivel_suciedad=5`) y `35` días sin lavar, pero como `tiempo_disponible_min=20` (< 30 min), la regla de negocio corrige la decisión a `express`:
```bash
curl -X POST "http://127.0.0.1:8000/api/recomendar/" \
  -H "Content-Type: application/json" \
  -d '{
    "nombre_cliente": "Juan Pérez",
    "placas": "ABC-123-A",
    "tamano_vehiculo": 3,
    "nivel_suciedad": 5,
    "dias_sin_lavar": 35,
    "tiene_pelo_mascota": false,
    "tiempo_disponible_min": 20
  }'
```

### 3.5 Recomendar paquete y crear orden — Caso 2: `ReglaPeloMascotaStrategy` (`POST /api/recomendar/`)
El modelo predice `basico` para un Sedán con suciedad ligera (`nivel_suciedad=2`) y `10` días sin lavar, pero al tener pelo de mascota (`tiene_pelo_mascota=true`) y `tiempo_disponible_min=75` (>= 60 min), la regla corrige la decisión a `detallado_interior`:
```bash
curl -X POST "http://127.0.0.1:8000/api/recomendar/" \
  -H "Content-Type: application/json" \
  -d '{
    "nombre_cliente": "María Fernanda Gómez",
    "placas": "JKL-789-B",
    "tamano_vehiculo": 2,
    "nivel_suciedad": 2,
    "dias_sin_lavar": 10,
    "tiene_pelo_mascota": true,
    "tiempo_disponible_min": 75
  }'
```

### 3.6 Recomendar paquete y crear orden — Caso 3: `ReglaLodoPesadoPickupStrategy` (`POST /api/recomendar/`)
Para una Pickup (`tamano_vehiculo=4`) con suciedad extrema (`nivel_suciedad=5`), `12` días sin lavar y `120` min disponibles (>= 100 min), el modelo predice `detallado_interior`, pero la regla de lodo pesado lo corrige a `premium_completo`:
```bash
curl -X POST "http://127.0.0.1:8000/api/recomendar/" \
  -H "Content-Type: application/json" \
  -d '{
    "nombre_cliente": "Roberto Hernández",
    "placas": "TRK-554-Z",
    "tamano_vehiculo": 4,
    "nivel_suciedad": 5,
    "dias_sin_lavar": 12,
    "tiene_pelo_mascota": false,
    "tiempo_disponible_min": 120
  }'
```

### 3.7 Consultar una orden guardada por su Folio único (`GET /api/ordenes/<folio>/`)
```bash
curl -X GET "http://127.0.0.1:8000/api/ordenes/LAV-8F3A12/" -H "Accept: application/json"
```


### 3.8 Asistente Inteligente (`POST /api/asistente/`) — Saludo y ayuda
```bash
curl -X POST "http://127.0.0.1:8000/api/asistente/" \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Hola buenos dias, que puedes hacer por mi?"}'
```

### 3.9 Asistente Inteligente (`POST /api/asistente/`) — Consulta de folio existente
```bash
curl -X POST "http://127.0.0.1:8000/api/asistente/" \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Cual es el estado del folio LAV-8F3A12?"}'
```

### 3.10 Asistente Inteligente (`POST /api/asistente/`) — Consulta de catálogo
```bash
curl -X POST "http://127.0.0.1:8000/api/asistente/" \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Cuales son los precios y duracion de los paquetes del catalogo?"}'
```

### 3.11 Asistente Inteligente (`POST /api/asistente/`) — Solicitud de recomendación
El asistente no inventa un paquete ni reemplaza al recomendador; responde con `accion_sugerida: "recomendar"` y remite a `POST /api/recomendar/`:
```bash
curl -X POST "http://127.0.0.1:8000/api/asistente/" \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Que paquete de lavado me recomiendas para mi camioneta?"}'
```

### 3.12 Asistente Inteligente (`POST /api/asistente/`) — Fuera de dominio
```bash
curl -X POST "http://127.0.0.1:8000/api/asistente/" \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Como va a estar el clima hoy y va a llover?"}'
```

---

## 4. Pipeline CI/CD con GitHub Actions

El repositorio incluye el flujo automatizado `.github/workflows/autolavado-ci.yml` en la raíz del repositorio, el cual se ejecuta en cada `push` o `pull_request` sobre `main`, `proyecto-1-autolavado` y `proyecto-2-autolavado` (y también de forma manual mediante `workflow_dispatch`):

1. **`backend-ml-tests` (CI Backend):** Instala dependencias de Python en `proyectos/Autolavado/autolavado_backend`, entrena ambos modelos (`ml/train_model.py` y `ml/train_assistant.py`), aplica migraciones, ejecuta `seed_catalogo`, valida con `manage.py check` y corre las pruebas unitarias/API (`manage.py test lavados -v 2`).
2. **`flutter-ci` (CI Frontend):** En `proyectos/Autolavado/autolavado_app`, prepara la plataforma Web, ejecuta `flutter pub get`, `flutter analyze`, `flutter test` y compila `flutter build web --release`.
3. **`e2e-playwright` (CI End-to-End):** Descarga los modelos `.joblib` y el build web compilado, levanta Django (`127.0.0.1:8000`) y Flutter Web (`localhost:8080`), corre `npx playwright test e2e/autolavado.spec.ts --project=chromium` dentro de `proyectos/Autolavado` y publica como artefactos descargables el reporte HTML junto con las 8 capturas de `proyectos/Autolavado/e2e/evidencias/`.
4. **`release-package` (CD Empaquetado):** Una vez aprobadas todas las pruebas anteriores, genera y publica el paquete comprimido `autolavado-release.tar.gz` con el backend, los modelos `.joblib` y el build web listo para despliegue.

---

## 5. Pruebas End-to-End Locales con Playwright

Con Django corriendo en `http://127.0.0.1:8000` y Flutter Web en `http://localhost:8080` (`flutter run -d web-server --web-port 8080`), ejecuta desde `proyectos/Autolavado/`:

```powershell
npx playwright test e2e/autolavado.spec.ts --project=chromium --headed
npx playwright show-report
```

---

## 6. Arquitectura de Microservicios y Tolerancia a Fallos

Además del modo monolito (`autolavado_backend`), el proyecto puede ejecutarse en arquitectura desacoplada de **API Gateway + 3 microservicios independientes**, manteniendo la app Flutter apuntando al mismo puerto `http://127.0.0.1:8000` sin cambiar su código cliente:

| Servicio | Puerto | Tecnología / Archivo | Responsabilidad |
| :--- | :---: | :--- | :--- |
| `api-gateway` | `:8000` | `microservicios/gateway/nginx.conf` (Docker) o `microservicios/gateway/app.py` (Local) | Puerta única CORS/HTTP, `/health/` y fallback de chat |
| `ms-catalogo-ordenes` | `:8001` | `autolavado_backend` (Django + SQLite) | Catálogo, órdenes, folios `LAV-XXXXXX`, orquestación y Plan B |
| `ms-recomendador` | `:8002` | `microservicios/ms_recomendador/app.py` | Inferencia `recomendador_autolavado.joblib` + reglas Strategy (`reglas.py`) |
| `ms-asistente` | `:8003` | `microservicios/ms_asistente/app.py` | Clasificador NLP `modelo_asistente.joblib` + `AsistenteHttpAdapter` |

### Levantar microservicios localmente en Windows PowerShell

```powershell
cd proyectos\Autolavado\microservicios
.\iniciar_microservicios.ps1
```

### Levantar microservicios con Docker Compose

```powershell
cd proyectos\Autolavado
docker compose up --build -d
```

### Cómo matar un microservicio y demostrar que la aplicación sigue funcionando

1. **Matar `ms-recomendador` (puerto `:8002`)**:
   - Local (PowerShell): `.\detener_microservicios.ps1 -Servicio ms-recomendador`
   - Docker: `docker compose stop ms-recomendador`
   - **Comportamiento:** `GET /health/` reporta `ms_recomendador: down`, pero **Catálogo**, **Consultar Folio** y **Asistente** siguen funcionando normal; además, `POST /api/recomendar/` activa **Plan B** (`plan_b: true`) usando las reglas operativas locales en `ms-catalogo-ordenes` y sigue generando folios `LAV-XXXXXX` en SQLite con código HTTP `201`.

2. **Matar `ms-asistente` (puerto `:8003`)**:
   - Local (PowerShell): `.\detener_microservicios.ps1 -Servicio ms-asistente`
   - Docker: `docker compose stop ms-asistente`
   - **Comportamiento:** **Catálogo**, **Recomendador** y **Consultar Folio** siguen funcionando normal (HTTP `200`/`201`), y si el usuario envía un mensaje al chat (`POST /api/asistente/`), el Gateway responde un JSON controlado (`HTTP 200`, `intencion: "servicio_no_disponible"`) para que Flutter muestre el aviso sin caerse.

3. **Ejecutar prueba automatizada completa de resiliencia (Chaos Test)**:
```powershell
python microservicios\test_microservicios_resiliencia.py
```

4. **Detener todos los microservicios locales**:
```powershell
.\detener_microservicios.ps1 -Servicio todos
```
