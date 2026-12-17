# Guía de Auditoría: Proyecto 3

**Alumno:** Cristian David Nuñez Cambron (`22120701`)  
**Equipo:** Joel Josafat, Cristian Mercado, Cristian David, Dylan Barranco, Kevin Alejandro

---

## Hoja 1: Portada
- **Reglas de auditoría:** 5 casillas marcadas `[X]`.
- **Equipo auditado / auditor:** Equipo Joel - CristianM - CristianD - Dylan - Kevin.
- **Dominio:** Entregas y envíos (implementación actual) / Reciclaje de residuos (diseño objetivo).

## Hoja 2: Recepción de evidencias
- **Evidencias recibidas:** `[X]` E1, `[X]` E2, `[X]` E3, `[ ]` E4, `[X]` E5, `[X]` E6.
- **Faltantes:** Falta código Flutter (E4) y entrenamiento del asistente conversacional (parte de E3 y E5). Hoy operan el cliente web HTML, el recomendador con `reglas.py` y los contenedores Docker.
- **Mapa AS-IS:**
  ```text
  Navegador -> :8080 Gateway Nginx -> Pedidos (folio) -> /sugerir -> Recomendar (.joblib + reglas.py)
                                               |
                                     (si falla -> Plan B camioneta)
  ```
- **Afirmación no demostrable aún:** Conexión en vivo de la app Android y del chat asistente contra el servidor.

## Hoja 3: Auditoría 1 — API y datos (Cristian David)
- **Casillas:** `[X]` 1, `[X]` 2, `[X]` 3, `[X]` 4, `[ ]` 5.
- **Endpoint:** `POST /pedidos` (o `POST /entregas/recomendar/`).
- **Entrada:** JSON con `distancia_km`, `peso_kg`, `hora_salida`, `clima`, `zona_destino`.
- **Salida:** `201 Created` con `folio`, `medio`, confianza y `corregido_por_reglas` (`400` ante entrada inválida).
- **Prueba de confirmación duplicada:** El primer envío crea el folio (`201`); el reintento con la misma llave de idempotencia devuelve el folio existente (`200` o `409`) sin duplicar el registro.

## Hoja 4: Auditoría 2 — Flutter web y móvil (Joel Josafat)
- **Casillas:** `[ ]` 1, `[ ]` 2, `[X]` 3, `[X]` 4, `[X]` 5.

| Escenario | Web actual | Android (pendiente) |
| :--- | :--- | :--- |
| API sin conexión | Muestra error de red en la respuesta. | Mostrar alerta sin conexión con botón de reintento. |
| HTTP 400 por datos inválidos | Muestra JSON de error con el campo inválido. | Resaltar campos y pedir corrección en formulario. |
| Modelo tarda 15 s | Timeout en `pedidos` y respuesta Plan B (`camioneta`). | Mostrar indicador de carga y recibir respuesta Plan B. |
| Pedido guardado, respuesta perdida | El usuario ve fallo de red; reintentar sin llave duplica folio. | Mostrar aviso de timeout y permitir consultar por folio. |

- **Componente:** `gateway/html/index.html` (`fetch("/pedidos")`) / en Flutter: pantalla de formulario `StatefulWidget`.
- **Acoplamiento evitado:** Mantiene reglas de negocio e inferencia ML fuera de la interfaz; cambiar un modelo o límite en el servidor no exige recompilar el cliente.

## Hoja 5: Auditoría 3 — IA integrada (Dylan Barranco)
- **Caso real:** Paquete de 0.31 kg a las 3:00 am -> Árbol propone `dron` (84.1%) -> `reglas.py` veta vuelo nocturno -> sale `moto` con `corregido_por_reglas: true`.
- **Consultas del asistente:** Folio X se consulta directo en BD; el motivo sale de la regla aplicada; los horarios vienen del corpus normativo.
- **Uso de IA en desarrollo:** Apoyó estructura y dataset; descartamos recargar `.joblib` por petición y usamos `@lru_cache` con reglas aisladas en `reglas.py`.

## Hoja 6: Auditoría 4 — Arquitectura y fallos (Cristian Mercado)
- **Clasificación:** `[X]` Servicios independientes (`microservicios-entregas` con 3 contenedores por HTTP; `plataforma-entregas` es Monolito Django + API).
- **Casillas de microservicios:** 4 marcadas `[X]`.

| Función ante caída de `recomendar` | Disponible | Comportamiento |
| :--- | :---: | :--- |
| Ver catálogo | Sí | Backend lee BD (`200 OK`). |
| Consultar folio | Sí | Servicio `pedidos` responde desde BD (`200 OK`). |
| Pedir recomendación nueva | Sí (Plan B) | `pedidos` detecta fallo/timeout y asigna `camioneta`. |
| Consultar horarios | Sí | Dato fijo sin dependencia del recomendador. |

- **Balance de complejidad:** Aceptamos red interna y timeouts para aislar modelos ML pesados y permitir despliegues de `recomendar` sin frenar `pedidos`.

## Hoja 7: Auditoría 5 — Patrones aplicados (Kevin Alejandro)

| Patrón | Ubicación | Problema que resuelve |
| :--- | :--- | :--- |
| Strategy | `reglas.py` / `medios.py` | Evita condicionales repetidos en vistas al variar transporte o modelo. |
| Adapter | `recomendar/app.py` | Convierte probabilidades `.joblib` al contrato JSON del dominio. |
| Repository | `entregas/models.py` (ORM) | Separa consultas SQL de vistas y permite pasar de SQLite a PostgreSQL. |
| Facade | `pedidos/app.py` (`crear_pedido`) | Coordina consulta a IA, Plan B y emisión de folio tras un solo endpoint. |
| Gateway | `gateway/nginx.conf` | Expone un solo puerto (`:8080`) y oculta servicios internos; BFF no hace falta. |
| Vista delgada | `gateway/html/index.html` | Captura datos y pinta JSON sin lógica de negocio. |
| Front Controller + Cache | `urls.py` y `@lru_cache` | Despacho centralizado y carga única del `.joblib` en RAM. |

- **Contraprueba (Adapter):** Quitar la capa adaptadora obligaría a la vista a manipular `pandas` y probabilidades de `scikit-learn`. Su costo es mantener un módulo intermedio pequeño.

## Hoja 8: Hallazgos

1. **Flutter y asistente pendientes (Crítico, Tarjetas 08/11):** Solo existe cliente web HTML y diseño documental. *Corrección:* crear app Flutter contra el Gateway y entrenar el clasificador de intenciones.
2. **Pedidos en RAM en microservicio (Mayor, Tarjeta 13):** `pedidos/app.py` guarda órdenes en memoria y se pierden al reiniciar. *Corrección:* conectar PostgreSQL/SQLite y exponer consulta `GET /pedidos/<folio>`.
3. **Sin llave de idempotencia en `POST /pedidos` (Menor, Tarjeta 01):** Un doble clic genera dos folios. *Corrección:* deshabilitar botón al enviar y validar encabezado/llave de idempotencia.

## Hoja 9: Defensa y dictamen
- **Postura:** Hallazgos aceptados; el dictamen exige corregir persistencia en microservicios y conectar Flutter antes de entrega final.
- **Defensa oral:**
  1. **Por qué microservicios:** `pedidos` y `recomendar` corren en contenedores separados comunicados por HTTP.
  2. **Si cae el modelo:** `pedidos` activa Plan B (`camioneta`) y sigue registrando envíos.
  3. **Separación UI / reglas:** Contrato JSON; `reglas.py` decide en servidor.
  4. **Qué patrón quitaríamos:** Microservicios en un equipo pequeño; un monolito modular en Django reduce operación.

## Hojas 10 a 12: Resumen de las 18 tarjetas

| # | Tarjeta | Estado | Respuesta breve |
| :---: | :--- | :--- | :--- |
| 01 | Dos clics, dos pedidos | Confirmado | Falta idempotencia en `POST /pedidos`; cada clic genera folio nuevo. |
| 02 | Puerta única | No aplica | En `docker-compose.yml` solo `:8080` sale al host. |
| 03 | La regla no figura | No aplica | La respuesta compara preferido vs final y reporta `corregido_por_reglas`. |
| 04 | Respuesta amplia | Pendiente | Revisar campos expuestos y control de sesión al consultar folio. |
| 05 | Funciona en Chrome | Pendiente | En emulador Android se usa `10.0.2.2`, no `localhost`. |
| 06 | Una lógica, dos copias | No aplica | El servidor (`reglas.py`) decide; el cliente solo valida forma. |
| 07 | Confianza alta inviable | No aplica | Se filtra con `es_posible`, pasa al siguiente del ranking y marca corrección. |
| 08 | Chat adivina folio | Pendiente | El bot debe consultar el folio en BD, no inventar texto. |
| 09 | RAG con datos vivos | No aplica | Datos vivos van a API/BD; el corpus cubre normativa y horarios fijos. |
| 10 | Entrena por petición | No aplica | Se entrena offline y el servicio carga `.joblib` con `@lru_cache`. |
| 11 | IA externa sin entrenar | Pendiente | Hay que entrenar el clasificador propio con el CSV de intenciones. |
| 12 | Cliente desacoplado | No aplica | Web y móvil comparten el mismo JSON ligero; no se requiere BFF. |
| 13 | Réplicas y BD local | Parcial | Django usa PostgreSQL compartido; Flask aún usa lista en RAM. |
| 14 | Servicio o módulo | No aplica | Desplegar juntos en un proceso es monolito modular, no microservicios. |
| 15 | Fallo contagioso | No aplica | Timeout de 3 s + Plan B evitan bloquear `pedidos` si cae `recomendar`. |
| 16 | Correo antes de confirmar | No aplica | Se dispara después del commit (`on_commit`), nunca antes. |
| 17 | Patrón innecesario | No aplica | Con una regla fija basta una función simple sin clases extra. |
| 18 | La IA dijo que sí | No aplica | El código debe demostrar la traducción real de probabilidades al dominio. |
