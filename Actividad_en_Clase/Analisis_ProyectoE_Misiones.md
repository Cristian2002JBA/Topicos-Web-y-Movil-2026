# Análisis de arquitectura: Proyecto E

**Alumno:** Cristian David Nuñez Cambron (`22120701`)

## Diagnóstico general

El proyecto concentra vista, SQL y reglas de negocio en los mismos archivos PHP (`index1.php`, `kardex1.php`, `pagar1.php`):
- `pagar.php` resuelve 30 pasarelas bancarias con un `switch` monolítico.
- `api.php` ejecuta `eval()` y lectura directa de archivos; `login1.php` concatena entrada HTTP en SQL.
- `funciones.php` acumula código repetido masivo y la base de datos mantiene decenas de tablas sin uso.

---

## Misión 1: El portal no es un patrón

| Problema | Capa | Patrón | Por qué este y no el vecino | Cuándo no aplicaría |
| :--- | :--- | :--- | :--- | :--- |
| `switch` con 30 bancos en `pagar.php` | Integración / Aplicación | Strategy + Adapter | Strategy intercambia el medio de cobro; Adapter traduce la API ajena de cada banco. Facade simplifica un subsistema propio, no aísla protocolos externos. | Si el portal operara con un único banco fijo sin cambios previstos. |
| SQL incrustado en `kardex.php` e `index1.php` | Datos | Repository | Separa las consultas del HTML y del dominio. Active Record acopla la entidad de negocio a la tabla SQL. | En scripts desechables o reportes CRUD triviales sin dominio. |
| Correo síncrono dentro de `pagar1.php` | Aplicación | Observer | Publica `PagoAcreditado` para avisar sin bloquear el cobro. Chain of Responsibility encadena pasos en serie sobre la misma petición. | Si enviar el correo formara parte obligatoria de la transacción síncrona. |
| Revisión manual de sesión en cada PHP | Políticas transversales | Intercepting Filter (middleware) | Aplica sesión y bitácora antes del controlador. Front Controller enruta; no sustituye la cadena de filtros. | Si la regla aplicara a un solo endpoint aislado. |
| `eval()` y acceso crudo a archivos en `api.php` | Integración | Command | Encapsula acciones permitidas en objetos validados. Interpreter evalúa gramáticas abiertas, justo el riesgo a eliminar. | En un motor real de expresiones dinámicas controladas. |
| Actualización de saldos sin transacción en `pagar1.php` | Datos / Dominio | Unit of Work | Agrupa cobro y alta en un solo commit atómico. Transaction Script ejecuta sentencias sueltas sin coordinar agregados. | En consultas de solo lectura (`GET`). |

---

## Misión 2: Una petición, varios patrones (`POST /pagos`)

1. **Enrutador (`Front Controller`):** Recibe `POST /pagos` y despacha al controlador sin archivos PHP sueltos.
2. **Middleware (`Intercepting Filter`):** Valida sesión activa y registra entrada en bitácora.
3. **Validación (`DTO / Command`):** Valida campos y llave de idempotencia antes de tocar el dominio.
4. **Servicio (`Service Layer`):** Orquesta el registro del pago y el alta de materias.
5. **Cobro (`Strategy` + `Adapter`):** Selecciona el medio elegido y traduce la respuesta del banco externo.
6. **Persistencia (`Repository` + `Unit of Work`):** Guarda pago y alta dentro de la misma transacción.
7. **Aviso (`Observer`):** Tras el commit, dispara el evento que encola correo y notificación a caja.

---

## Misión 3: Políticas transversales

### 1. Cuándo usar Front Controller
Cuando varias rutas comparten enrutamiento, manejo global de errores y arranque del framework. Elimina los bloques repetidos en decenas de archivos PHP.

### 2. Mecanismo nativo por framework
- **Spring:** `DispatcherServlet` como frontal; `FilterChain` y `HandlerInterceptor` para la cadena.
- **Laravel:** `public/index.php` con `Router` y grupos `Route::middleware(...)`.
- **Express:** Instancia `app` / `express.Router` y pila `app.use(...)`.

### 3. Orden de la cadena y error de autenticar al final
Orden: `Bitácora -> Autenticación -> Validación de cupo -> Caso de uso (pago y alta)`.

Autenticar después de cobrar deja cargos aplicados a usuarios sin identidad verificada: si la sesión falla al final, el banco ya descontó el monto y el sistema queda en estado inconsistente.

### 4. Qué queda fuera de la cadena
La cadena solo resuelve infraestructura (sesión, logs, CORS, rate limit). Cálculos académicos, montos y reglas de inscripción viven en el dominio, nunca en el middleware.
