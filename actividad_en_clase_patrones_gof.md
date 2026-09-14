# Actividad en clase — ¿Qué está pasando aquí?
## **Nombres :** Cristian David Nuñez Cambron
## Cristian Mercado Martin
## Joel Josafat Hernandez Saucedo
## Kevin Alejando Cuevas Crisantos
## Paso 1 — Cuenten el inconveniente con sus palabras

| # | Cuál es el inconveniente principal (una frase) | Qué está cambiando o va a cambiar | Qué no debería reescribirse cada vez | Qué se mezcló que no debía |
| :--- | :--- | :--- | :--- | :--- |
| **1** | El cálculo de envíos está condicionado rígidamente al tipo de transporte. | Los medios de transporte disponibles (ej. triciclo eléctrico). | La lógica central de asignación y cálculo de rutas. | Las reglas de negocio generales con los detalles de cada vehículo. |
| **2a** | El sistema depende directamente de la estructura de datos del proveedor de IA. | Los nombres y formatos de la API externa (ej. `route_hint` a `vehicle`). | El modelo de datos interno de nuestra plataforma. | Nuestro código de dominio con la sintaxis del servicio externo. |
| **2b** | La plataforma no tiene tolerancia a fallos ante la desconexión de servicios externos. | La disponibilidad de la IA o del mapa. | El acceso a los datos históricos y almacenamiento local. | La consulta de base de datos con la llamada en vivo a la IA. |
| **3** | El flujo de la transacción está atado al éxito de una notificación secundaria. | El servicio de correo electrónico (puede fallar). | El estado del pedido y el registro del cobro. | El proceso crítico (cobro) con un proceso secundario (aviso por correo). |
| **4** | El formato de respuesta de la plataforma no se adapta bien a diferentes dispositivos. | El cliente que hace la petición (panel web vs. app móvil). | La lógica para recuperar la información del pedido. | La extracción de datos con la capa de presentación (HTML vs JSON). |
| **5** | Manejo de múltiples clientes de forma monolítica. | Los requerimientos de interfaz de web y móvil. | El núcleo operativo de la plataforma. | El enrutamiento web con la API de la app móvil. |
| **6** | Bloqueo del sistema cuando servicios no críticos fallan. | El estado de los servicios de terceros. | La operatividad básica del sistema (ver pedidos). | La dependencia de lectura con la dependencia de generación de mapas. |
| **7** | Complejidad innecesaria para una función de solo lectura (generar un PDF). | El formato o la plantilla del PDF de la factura/reporte. | Todo el sistema subyacente para sacar un simple reporte. | Patrones de alta complejidad (Event Sourcing) con consultas simples. |

### Preguntas de comprobación

* **Si mañana aparece un quinto medio —un triciclo eléctrico—, ¿cuántos archivos abrirían hoy?**
  Hoy probablemente habría que abrir y modificar múltiples archivos (donde haya `if/switch` evaluando el tipo de vehículo para tarifas, velocidades, etc.). Lo ideal sería abrir solo uno (crear la nueva clase `TricicloElectrico`).
* **Si el proveedor de IA cambia route_hint por vehicle, ¿se rompe también el panel? ¿Y la app?**
  Sí, si el sistema propaga esa respuesta cruda desde el backend hasta el frontend. Se romperían ambos clientes porque esperan la llave antigua.
* **Si el correo al cliente falla, ¿el cobro se deshace?**
  Actualmente sí, porque están acoplados secuencialmente. Si ocurre una excepción al enviar el correo, la transacción de base de datos hace un *rollback*, cancelando un cobro que ya era exitoso.
* **Si la IA está caída, ¿pueden ver un pedido que ayer sí se guardó?**
  Hoy no, porque al cargar la vista del pedido el sistema intenta consultar a la IA/Mapa en tiempo real antes de renderizar la pantalla, bloqueando el acceso a datos que ya están en la base de datos.

---

## Paso 2 — Pongan un nombre del catálogo (o escriban «ninguno»)

| # | Nombre del catálogo, o «ninguno» | ¿Por qué este? (con algo del relato) | Uno que se parece pero no es (y por qué) |
| :--- | :--- | :--- | :--- |
| **1** | **Strategy** | Permite encapsular el comportamiento de cada vehículo. Si entra un triciclo, solo se añade una nueva estrategia de cálculo sin tocar el resto. | **State:** Se parece, pero el vehículo no cambia de estado en tiempo de ejecución; es un algoritmo fijo por transporte. |
| **2a** | **Adapter** | Crea una barrera entre nuestra plataforma y la IA. Si ellos cambian `route_hint` por `vehicle`, solo se ajusta el adaptador y la app ni se entera. | **Facade:** Facade simplifica una interfaz compleja, pero aquí queremos traducir una estructura de datos (adaptar), no solo simplificar. |
| **2b** | **Proxy** (o Decorator) | Podemos usar un Proxy para interceptar la llamada a la IA: si hay respuesta, la entrega; si está caída, devuelve el último resultado guardado en caché. | **Observer:** No sirve aquí porque no buscamos notificar eventos, sino controlar el acceso directo al objeto que hace la petición. |
| **3** | **Observer** | Desacopla el pago del correo. El "módulo de cobro" notifica que se pagó. El "módulo de correo" escucha y envía el email sin afectar el cobro si falla. | **Mediator:** Aunque centraliza comunicación, Observer es mejor para flujos unidireccionales (evento -> reacción). |
| **4** | **Builder** | Permite construir la misma representación de un pedido en diferentes formatos paso a paso (armando HTML para web o JSON para app). | **Factory Method:** Factory crea familias de objetos completos de un tirón, Builder permite armar representaciones complejas por partes. |
| **5** | **Ninguno** | Atender a varios clientes (web/app) es un tema de arquitectura (BFF o APIs REST), no un patrón de diseño GoF clásico. | Estaríamos tentados a usar **Abstract Factory** para las vistas, pero hoy esto se maneja separando frontend de backend. |
| **6** | **Ninguno** | Que la plataforma sobreviva a la caída de la IA o el mapa se resuelve con tácticas de resiliencia (Circuit Breaker), no con GoF. | Podría pensarse en **Chain of Responsibility**, pero no es una cadena de peticiones lógicas, es un fallo de red. |
| **7** | **Ninguno** | CQRS y Event Sourcing sobran para un simple PDF. Es sobre-ingeniería pura. Se resuelve con KISS (una consulta SQL directa). | Se podría inventar usar **Memento** para sacar la "foto" de los datos, pero es forzar un patrón. |

---

## Paso 3 — Un conflicto y el cliente web + móvil

**Punto elegido:** Punto 2a / 5 (Acoplamiento a la API externa y atención a clientes Web/Móvil).

* **El primer corte (sin rehacer todo el sistema):**
  Para frenar el problema de que el panel o la app se rompan cuando la IA cambia de `route_hint` a `vehicle`, haríamos un mapeo intermedio justo antes de que los datos salgan al cliente. Crearíamos una pequeña capa transformadora (un DTO o un Adapter sencillo en el backend) que tome el JSON crudo del proveedor y lo traduzca siempre a un objeto estandarizado de nuestra plataforma (ej. `vehiculo`).

* **Qué parte no tocaríamos al hacer este corte:**
  No tocaríamos el código frontend de la aplicación móvil ni del panel web (ambos seguirían consumiendo los mismos datos sin enterarse de los cambios en la API externa), ni tocaríamos la base de datos subyacente.

* **Cómo se nota que hay web y móvil (Qué es igual y qué cambia):**
  * *Qué queda igual:* La semántica de los datos y el estado de dominio no cambia. Un pedido es un pedido, su estado (Entregado, En ruta) y la información central son idénticos tanto si lo lee un navegador como un teléfono.
  * *Qué sí puede cambiar:* La presentación de esos datos. El panel web podría requerir recibir HTML pre-renderizado con un mapa interactivo ya montado en un bloque, mientras que la app móvil solo necesita un JSON ligero (`{ "lat": 19.4, "lon": -99.1 }`) porque el celular usa sus propias bibliotecas nativas de UI para dibujar el mapa.
