           ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
             EXAMEN — MICROSERVICIOS, GATEWAY Y EL MONOLITO
                                CON API
              Tópicos Selectos de Tecnologías Web y Móvil

                            Eduardo Alcaraz
           ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Nombre: Cristian David Nuñez Cambron (22120701)   Calificación :_________


Indicaciones
════════════

  Este examen *no* se aprueba de memoria. Casi todas las preguntas
  tienen una respuesta que «suena bien» y está mal, o dos opciones
  defendibles donde se califica el argumento.

  Reglas:

  • Expliquen el *porqué*. Una conclusión sin razonamiento vale la mitad
    (o menos).
  • Cuando digan «depende», digan *de qué*.
  • No hace falta código que compile; sí hace falta que el diseño cierre
    (quién llama a quién, qué pasa si algo falla, qué ve el cliente).
  • Pueden dibujar. Un dibujo contradictorio con el texto resta.

  Puntaje: *100 puntos* (10 × 10).


1 — La frase del compañero (10 puntos)
══════════════════════════════════════

  En el pizarrón quedó:

        La API separa clientes del servidor; los microservicios
        separan servidores entre sí.

  Un compañero dice: «Entonces, si mi monolito Django expone una API y
  además lo meto en Docker, ya cumplí las dos mitades de la frase.»

  a) Desarmen su argumento.

    - ¿Qué parte de la frase cree cumplir con la API? Cree que al exponer rutas HTTP en JSON ya separó por completo el cliente del servidor.

    - ¿Qué parte cree cumplir con Docker? Cree que empaquetar su aplicación en un contenedor equivale a tener servidores separados entre sí.

    - ¿En qué se equivoca en cada una? Exponer una API separa la comunicación externa, pero no cambia la estructura interna del servidor (e incluso puede mantener acoplamiento si filtra su esquema interno). Docker solo aísla y empaca un entorno de ejecución; meter todo un sistema dentro de un único contenedor sigue siendo un solo servidor lógico y un solo despliegue.

  b) Den un contraejemplo mínimo: mismo código Django, *con* API y *con* Docker, que *sigamos* pudiendo llamar monolito. ¿Qué tendría que añadir (o partir) para que deje de serlo?

    - Contraejemplo: un solo proyecto Django dentro de un contenedor Docker que expone `POST /pedidos/` y `GET /usuarios/` en JSON contra una única base de datos compartida. Sigue siendo monolito porque todas las funcionalidades comparten memoria, proceso, dependencias y ciclo de despliegue.
    - Para que deje de serlo habría que extraer al menos un módulo (por ejemplo, el recomendador ML) a un servicio aparte con su propia imagen, proceso y base de datos o estado propio, comunicándose por red (HTTP o mensajería) y desplegándose de forma independiente.

  c) ¿La frase del pizarrón habla de *tecnologías* (Docker, REST) o de *límites de proceso / despliegue*? Defiendan su lectura con lo que vieron en clase.

    - Habla de **límites de proceso, despliegue y fallo**, no de tecnologías específicas.
    - Se pueden tener microservicios sin Docker (procesos separados corriendo en distintos servidores o máquinas virtuales) y se puede usar Docker y REST en un monolito (un solo contenedor sirviendo una API REST). Lo que define a los microservicios es poder desplegar, escalar y aislar fallos de cada servicio por separado.


2 — Tres rutas, una trampa (10 puntos)
══════════════════════════════════════

  El equipo muestra este `urls.py' de un solo proyecto Django:

  ┌────
  │ path("usuarios/", ...),
  │ path("pedidos/", ...),
  │ path("recomendar/", ...),
  └────

  y este `docker-compose.yml':

  ┌────
  │ services:
  │   api:
  │     build: .
  │     ports: ["8000:8000"]
  │     deploy:
  │       replicas: 3
  └────

  Afirman: «Tres rutas + tres réplicas = microservicios con alta
  disponibilidad.»

  a) Separen las dos ideas que mezclaron (rutas vs réplicas). ¿Qué problema resuelve cada una y cuál *no* resuelve?

    - **Rutas (`urls.py`):** solo organizan y despachan peticiones HTTP hacia distintas vistas dentro del *mismo* código y proceso. No resuelven aislamiento de fallos, ni dependencias distintas, ni despliegues independientes.
    - **Réplicas (`replicas: 3`):** crean tres copias idénticas del mismo monolito para repartir carga y tolerar la caída de una instancia. No dividen responsabilidades ni evitan que un cambio menor obligue a reconstruir y redesplegar todo el sistema.

  b) Si una de las tres réplicas se cae a mitad de un `POST /pedidos', ¿el sistema dejó de ser monolito? ¿Por qué sí o por qué no?

    - No deja de ser monolito. Que las otras dos réplicas sigan atendiendo peticiones solo demuestra tolerancia a fallos por replicación horizontal.
    - Las tres copias siguen ejecutando el mismo paquete indivisible: si una fuga de memoria en `recomendar/` tumba instancias o un despliegue introduce un error en `usuarios/`, todas las rutas de la réplica afectada caen juntas.

  c) Rediseñen *solo con palabras* el `compose' para que sí ilustre microservicios (nombres de servicios y responsabilidades; no hace falta YAML perfecto). ¿Cuántas *imágenes distintas* mínimo y por qué esa cantidad?

    - Servicios en el `compose`:
      1. `gateway`: proxy inverso (Nginx) único expuesto al exterior (`:8080`), sirve archivos estáticos y enruta tráfico hacia los servicios internos.
      2. `usuarios`: gestiona autenticación y cuentas con su propia base de datos (`db-usuarios`).
      3. `pedidos`: registra órdenes, genera folios y persiste en su propia base de datos (`db-pedidos`), consultando por red interna a `recomendar`.
      4. `recomendar`: ejecuta la inferencia ML (`.joblib` + reglas de negocio), sin acceso directo a la BD de pedidos ni usuarios.
    - **Mínimo 3 imágenes propias de negocio** (`usuarios`, `pedidos`, `recomendar`), además de la imagen estándar del gateway y las bases de datos, porque cada servicio de negocio debe empaquetar únicamente sus dependencias y versionarse/desplegarse sin arrastrar a los demás.


3 — El gateway que «hace de más» (10 puntos)
════════════════════════════════════════════

  Les proponen este diseño «para no complicar»:

        Un solo contenedor nginx+Python que: valida el JWT, elige
        el medio con el `.joblib', guarda el pedido en SQLite,
        manda el correo y devuelve el HTML.

  Lo llaman «API Gateway».

  a) ¿Es un gateway? Si no, ¿qué es? Usen la analogía del recepcionista (o otra) y digan qué oficios mezclaron.

    - No es un API Gateway; es un **monolito empaquetado en un contenedor**.
    - Con la analogía del recepcionista: el gateway debería limitarse a recibir a la visita en la puerta, verificar su pase (JWT), aplicar control de acceso y enviarla a la oficina correcta. Aquí pusieron al recepcionista a calcular rutas con modelos ML (`.joblib`), archivar expedientes en bodega (SQLite), enviar cartas (correo SMTP) y armar la vista HTML.

  b) Mencionen *tres* consecuencias malas de ese diseño cuando el modelo pesado se reentrena cada semana y el correo empieza a fallar.

    1. **Indisponibilidad en cada actualización del modelo:** reentrenar y reemplazar el `.joblib` obliga a reconstruir y reiniciar todo el contenedor, interrumpiendo el login, la creación de pedidos y la entrega del HTML.
    2. **Fallo en cascada por el correo:** si el servidor SMTP tarda o cae, los trabajadores del proceso quedan bloqueados esperando respuesta y dejan de atender pedidos nuevos o tráfico web.
    3. **Contención de recursos y bloqueo en SQLite:** la carga de CPU/RAM del modelo compite con el servicio web, y al usar SQLite embebido dentro del mismo contenedor tampoco puedes escalar réplicas sin corromper o bloquear escrituras concurrentes.

  c) Partan ese contenedor en piezas. Para cada pieza digan: ¿queda en el borde (gateway) o detrás? No inventen diez servicios: el mínimo que separe borde, logística e (si hace falta) aviso.

    - **En el borde (`gateway` con Nginx):** terminación TLS, verificación básica de token/rate limiting, entrega del HTML estático y enrutamiento de rutas `/api/*`.
    - **Detrás (`pedidos` + BD relacional):** valida el pedido, crea el folio, guarda en BD transaccional y coordina el fallback (Plan B) si el recomendador falla.
    - **Detrás (`recomendar`):** carga los `.joblib` y aplica reglas deterministas; así se reentrena y actualiza cada semana sin tocar `pedidos` ni el borde.
    - **Detrás (`notificaciones` / worker):** lee de una cola o recibe el evento tras confirmar el pedido para enviar el correo de forma asíncrona sin frenar la respuesta HTTP.


4 — `localhost', la trampa favorita (10 puntos)
═══════════════════════════════════════════════

  Pedidos corre en un contenedor. Recomendar en otro, misma Compose.
  Alguien «arregla» la conexión así:

  ┌────
  │ RECOMENDAR_URL=http://127.0.0.1:8002
  └────

  En su laptop, *sin* Docker, ese `curl' a `127.0.0.1:8002' sí
  funcionaba.

  a) Expliquen por qué en Compose ese arreglo suele fallar *aunque* Recomendar esté sano. ¿A qué proceso apunta `127.0.0.1' desde dentro de Pedidos?

    - Cada contenedor tiene su propio *network namespace* con su propia interfaz de loopback (`127.0.0.1`).
    - Desde dentro del contenedor `pedidos`, `127.0.0.1:8002` apunta al **propio contenedor `pedidos`**, no a la máquina host ni al contenedor `recomendar`. Como dentro de `pedidos` no hay ningún proceso escuchando en el puerto `8002`, la conexión falla con `Connection refused`.

  b) ¿Por qué `http://recomendar:8002' sí tiene chance de funcionar? ¿Quién «inventa» el nombre `recomendar'?

    - Docker Compose crea una red virtual interna compartida para los servicios del archivo y levanta un **servidor DNS embebido de Docker (`127.0.0.11`)**.
    - El nombre `recomendar` proviene de la clave del servicio declarada en `docker-compose.yml`; el DNS interno de Docker lo resuelve automáticamente hacia la IP virtual vigente del contenedor `recomendar`.

  c) Ahora Recomendar se muda a la laptop de otro alumno (`192.168.0.57'). Escriban la URL que pondrían *y* dos cosas que tienen que ser verdad en la WiFi para que no sea teatro (puertos, firewall, etc.). Si solo cambian la URL y nada más, ¿qué puede seguir zfallando?

    - **URL:** `http://192.168.0.57:8002`
    - **Dos condiciones necesarias:**
      1. Ambos equipos deben estar en la misma red WiFi **sin aislamiento de clientes (*AP isolation*)** para que exista conectividad directa entre IPs locales.
      2. En la laptop `192.168.0.57`, el servicio debe escuchar en `0.0.0.0:8002` (con el puerto `8002:8002` publicado si corre en Docker) y el **firewall** del sistema operativo debe permitir tráfico TCP entrante en el puerto `8002`.
    - **Si solo cambian la URL:** la petición puede seguir fallando por firewall bloqueando el puerto, porque el servidor quedó enlazado solo a `127.0.0.1` en vez de `0.0.0.0`, o porque el DHCP le asigne otra IP a la laptop al reconectarse.


5 — Fallo parcial con números (10 puntos)
═════════════════════════════════════════

  Escenario medido en laboratorio (inventado pero coherente):

  • 1000 `POST /pedidos' por hora en promedio.
  • Recomendar tarda 200 ms cuando está bien.
  • El 5 % del tiempo Recomendar no responde (timeout 3 s).
  • Pedidos, si hay timeout, usa plan B (moto) y responde 200 en 50 ms.
  • El gateway añade 5 ms.

  a) En la hora «normal» (Recomendar bien), ¿el cliente espera ~200 ms o ~3 s? ¿Quién pone el tiempo dominante?

    - Espera **~200 ms** (aproximadamente 255 ms contando 5 ms de gateway + 200 ms de Recomendar + procesamiento local de Pedidos), muy lejos de 3 s.
    - El tiempo dominante lo impone **Recomendar** (200 ms frente a 5 ms del gateway).

  b) En el 5 % malo, con plan B: ¿el cliente ve error o pedido creado? ¿Qué «mentira útil» están aceptando (medio quizá no óptimo)?

    - El cliente ve un **pedido creado con éxito (`200 OK`)** después de ~3.05 s (3 s de timeout hacia Recomendar + 50 ms de Plan B + 5 ms de gateway), sin recibir pantalla de error.
    - La **«mentira útil»** es aceptar un medio de envío por defecto (`moto`) que funciona y es válido para despachar aunque quizá no sea el más barato o preciso que habría elegido el modelo ML, priorizando la continuidad del negocio sobre la perfección de la recomendación (dejando registrado en BD que se usó fallback).

  c) Un compañero dice: «Mejor que Pedidos *reintente* 10 veces hasta que Recomendar vuelva; así nunca usamos plan B.» ¿Qué le pasa a la cola de peticiones y al gateway si Recomendar está caído 10 minutos? ¿Plan B siempre es peor que reintentar? Argumenten.

    - Con 10 reintentos de 3 s, cada petición bloquea un trabajador de `pedidos` hasta **30 segundos**. Con ~1000 `POST /pedidos` por hora (~16-17 por minuto), durante una caída de 10 minutos se acumulan peticiones retenidas, los workers/hilos se saturan por completo, la cola colapsa y el gateway empieza a devolver `502 Bad Gateway` o `504 Gateway Timeout` a todos los clientes.
    - **Plan B no es peor que reintentar:** cuando una dependencia externa está caída, degradar rápido (y mejor aún si se combina con un *Circuit Breaker* que evite esperar 3 s en cada petición tras detectar fallos consecutivos) mantiene vivo el sistema. Los reintentos cortos (1 o 2 con *backoff*) solo sirven para microcortes momentáneos de red, nunca para caídas sostenidas de minutos.


6 — Apagan el «edificio equivocado» (10 puntos)
═══════════════════════════════════════════════

  Tres contenedores: gateway, pedidos, recomendar. Hacen tres
  experimentos *por separado*:

  1. `docker compose stop gateway'
  2. `docker compose stop pedidos'
  3. `docker compose stop recomendar'

  Para *cada* experimento digan qué ve el navegador en `http://IP:8080/' (página / crear pedido) y qué sigue vivo por dentro. No basta «no jala»: digan *qué* no jala y qué sí podría seguir respondiendo si alguien hablara por dentro de la red.

  Luego: ¿en cuál de los tres el sistema «parece» más muerto hacia afuera aunque más piezas sigan arriba? ¿Qué les enseña eso del borde?

  - **Experimento 1 (`stop gateway`):**
    - *Qué ve el navegador:* error de conexión inmediata (`ERR_CONNECTION_REFUSED` / no se puede acceder al sitio); ni siquiera carga la página HTML inicial ni permite enviar pedidos porque `:8080` dejó de escuchar.
    - *Qué sigue vivo por dentro:* tanto `pedidos` (`:8001`) como `recomendar` (`:8002`) siguen activos y sanos; si alguien les hablara desde dentro de la red Docker responderían con normalidad.
  - **Experimento 2 (`stop pedidos`):**
    - *Qué ve el navegador:* la página principal (`index.html`) **sí carga**, porque la sirve el `gateway`, pero al intentar crear o consultar un pedido el gateway devuelve `502 Bad Gateway` (o `504`) al no alcanzar a `pedidos`.
    - *Qué sigue vivo por dentro:* `gateway` y `recomendar` siguen levantados (`recomendar` respondería a `POST /sugerir` dentro de la red interna).
  - **Experimento 3 (`stop recomendar`):**
    - *Qué ve el navegador:* la página carga normal y al crear un pedido **sigue funcionando** (responde `200`/`201` con un ligero retraso del timeout) porque `pedidos` activa el Plan B y asigna el medio de respaldo.
    - *Qué sigue vivo por dentro:* `gateway` y `pedidos` siguen operando; solo falla el servicio `recomendar`.
  - **Conclusión:** el sistema parece completamente muerto hacia afuera en el **experimento 1 (`stop gateway`)**, aunque 2 de los 3 servicios (toda la lógica de negocio e IA) sigan intactos por dentro. Esto demuestra que el borde es un **punto único de fallo crítico**: debe ser ligero, estable y contar con redundancia/monitoreo porque si cae la puerta de entrada, todo el sistema se vuelve invisible para el usuario.


7 — WiFi del salón, conflicto de roles (10 puntos)
══════════════════════════════════════════════════

  Cuatro alumnos:

  • Ana: gateway + HTML
  • Beto: pedidos
  • Carla: recomendar
  • Diana: «yo también levanté un gateway en mi laptop por si Ana falla»

  Todos en la misma WiFi. El cliente (otro equipo) configura a veces la
  IP de Ana y a veces la de Diana.

  a) ¿Qué problema de *diseño* introdujo Diana aunque «todo responda 200»? (Piensen en una sola puerta vs dos puertas.)

    - Rompió el principio de **puerta única** e introdujo un escenario de *split-brain* en el borde: ahora hay dos entradas independientes con configuraciones, versiones de HTML o reglas de enrutamiento que pueden divergir sin control.
    - Además, la bitácora y métricas quedan partidas en dos equipos y, si un cliente reintenta un `POST` cambiando de la IP de Ana a la de Diana, puede provocar inconsistencias o pedidos duplicados. La alta disponibilidad requiere balanceo automático o failover transparente detrás de una sola dirección, no dos gateways manuales separados.

  b) Beto configuró `RECOMENDAR_URL=http://localhost:8002' porque en su máquina desarrolló Pedidos y Recomendar juntos. En el salón Recomendar está en la laptop de Carla. ¿Qué falla y cómo lo corrigen *sin* juntar otra vez los dos servicios en la laptop de Beto?

    - Falla porque `localhost` en la laptop de Beto apunta a la propia máquina de Beto, donde no hay ningún servicio `recomendar` corriendo (o habría uno viejo distinto al de Carla).
    - **Corrección:** actualizar la variable de entorno en la laptop de Beto a `RECOMENDAR_URL=http://<IP-de-Carla>:8002`, asegurando que el servicio de Carla escuche en `0.0.0.0:8002` y su firewall acepte conexiones entrantes en ese puerto, manteniendo ambos procesos separados.

  c) La WiFi del campus aísla clientes («AP isolation»). `ping' entre alumnos falla. ¿Pueden hacer la práctica tal cual? Si no, propongan *un* plan B de laboratorio que preserve la lección «procesos separados» (aunque no sea WiFi del salón).

    - **No se puede tal cual**, porque con *AP isolation* el punto de acceso bloquea toda comunicación directa entre laptops de la misma red WiFi.
    - **Plan B:** crear un hotspot móvil compartido (sin aislamiento de clientes), conectar las laptops mediante un switch/router propio de laboratorio, o usar una red virtual overlay (como Tailscale o ZeroTier) para que las máquinas se alcancen por IP conservando procesos y hosts físicamente separados.


8 — El front que conoce demasiado (10 puntos)
═════════════════════════════════════════════

  El HTML hace esto al enviar el formulario:

  ┌────
  │ await fetch("http://192.168.1.20:8002/sugerir", { ... }); // Recomendar
  │ await fetch("http://192.168.1.30:8001/pedidos", { ... }); // Pedidos
  └────

  El autor dice: «Más rápido: me salto el gateway.»

  a) Listen *tres* problemas (seguridad, cambio de IP, orden de
  llamadas, consistencia del folio, CORS, etc.).

    1. **Seguridad y control de acceso:** ambos servicios internos quedan expuestos directo al cliente sin punto central para validar JWT, aplicar *rate limiting* ni gestionar cabeceras CORS.
    2. **Acoplamiento frágil a IPs y puertos:** si `recomendar` o `pedidos` cambian de IP, puerto o se replican detrás de un balanceador, el código del navegador se rompe y exige actualizar a todos los clientes.
    3. **Falta de atomicidad y manipulación desde el cliente:** al hacer dos llamadas separadas desde el navegador, un usuario puede alterar el medio recomendado antes del segundo `fetch`, o puede fallar la segunda llamada dejando trabajo perdido/duplicado sin respaldo en servidor.

  b) Rediseñen la secuencia correcta con gateway: *una* llamada desde el
  navegador. ¿Quién habla con Recomendar y por qué no el navegador?

    - **Secuencia correcta:** `Navegador -> POST /pedidos (Gateway :8080) -> Pedidos -> (red interna) POST http://recomendar:8002/sugerir -> Pedidos guarda y responde 201 al Gateway -> Navegador`.
    - Quien habla con Recomendar es **`pedidos`** por la red interna, nunca el navegador, porque el cliente no debe conocer la topología ni IPs internas, se evitan problemas de CORS, y el backend garantiza la aplicación real de reglas, timeout y Plan B.

  c) El selector de modelo (`arbol=|=bosque=|=red') va en el JSON. Si el
  front llama directo a Recomendar *y* a Pedidos, ¿quién debería crear
  el folio para no duplicar lógica? ¿Qué invariante rompen si los dos
  «crean» algo?

    - El folio debe crearlo únicamente **`pedidos`**, que es el dueño del ciclo de vida de la orden y su persistencia.
    - Si tanto Recomendar como Pedidos crean registros o identificadores por separado, se rompe la invariante **«un pedido = exactamente un folio consistente»**, generando folios huérfanos en un servicio cuando el otro falla o folios duplicados/desincronizados.


9 — El LLM vendedor (10 puntos)
═══════════════════════════════

  Producto: tienda + envíos.

  • Modelo `.joblib': medio de transporte.
  • LLM: texto para convencer al cliente en la ficha del producto.

  Un arquitecto propone *un solo* microservicio `cerebro' que: recibe el
  carrito, elige el medio con el árbol *y* genera el pitch de ventas con
  el LLM, todo en la misma petición `/inteligente'.

  a) Critiquen el nombre y el corte. ¿Qué dos oficios distintos
  mezclaron? ¿Qué falla cuando el LLM tarda 8 s y el despacho necesita
  responder en < 500 ms?

    - El nombre **`cerebro`** es ambiguo y esconde un cajón de sastre (*God Service*). Mezcla dos oficios con perfiles técnicos opuestos: **cálculo determinista/ML rápido** de logística (`.joblib`, CPU ligero, latencia esperada < 500 ms, crítico para cerrar envíos) y **generación de lenguaje natural** con un LLM (GPU pesada, latencia de ~8 s, prescindible si se muestra un texto base).
    - Si el LLM tarda 8 s en la misma petición `/inteligente`, el flujo de despacho nunca cumple su SLA de < 500 ms: queda bloqueado esperando texto comercial y una falla o sobrecarga del LLM paraliza la capacidad de despachar pedidos.

  b) Propongan dos endpoints (o dos servicios) y digan cuál usa el
  *front de tienda* y cuál el *flujo de pedido/envío*.

    - **`POST /recomendar` (servicio `recomendar`, `.joblib` + reglas):** lo consume el **flujo de pedido/envío** (a través de `pedidos`) cuando el cliente confirma su compra.
    - **`POST /productos/{id}/pitch` (servicio `asistente-ventas` con LLM, caché y texto estático de respaldo):** lo consume el **front de tienda** de forma independiente o diferida al mostrar la ficha del producto.

  c) El LLM vive en un server con GPU en otra red. El front de tienda
  ¿apunta a la GPU o al gateway? Si mañana cambian de proveedor LLM
  (otro host), ¿qué archivo/config quieren tocar *una sola vez*?

    - El front de tienda apunta siempre al **gateway** (nunca directo a la IP de la GPU ni manejando llaves API en el navegador).
    - Si mañana cambian de proveedor o host LLM, solo se actualiza **una vez** la configuración/variables de entorno del adaptador en el servicio `asistente-ventas` (por ejemplo `LLM_BASE_URL` y `LLM_API_KEY`), sin tocar ni el front ni el gateway.


10 — El inversionista y la semana imposible (10 puntos)
═══════════════════════════════════════════════════════

  Hoy:

  • Panel interno: monolito Django (funciona, poco tráfico).
  • App clientes: gateway + pedidos + recomendar.
  • Idea: LLM de ventas (aún no).
  • Equipo: 5 personas.
  • Inversionista: «Todo a microservicios en 7 días, incluido el panel,
    o no hay dinero.»

  a) Escriban la respuesta al inversionista (máx. 8 líneas) con postura
  *y* riesgo concreto si obedecen a ciegas.

    - «No vamos a partir el panel interno en 7 días: ya funciona con poco tráfico y dividirlo a la fuerza con un equipo de 5 personas introduce fallos de red, inconsistencia de datos distribuida y frena el negocio sin resolver ningún cuello de botella real. La arquitectura ya separa lo que sí cambia rápido (`gateway` + `pedidos` + `recomendar`). Esta semana aseguramos el borde con autenticación y *rate limit*, sacamos el reentrenamiento del `.joblib` a un proceso independiente y desplegamos el LLM detrás de un servicio aislado con *timeout* y texto de respaldo.»

  b) Ordenen *estas cuatro* iniciativas de más a menos urgente para
  *esta* semana y justifiquen el orden (no el catálogo soñado):

  1. Partir el panel Django en 6 microservicios.
  2. Sacar el reentrenamiento del `.joblib' a un pipeline que no tumbe
     Pedidos.
  3. Meter auth + rate limit en el gateway público.
  4. Subir el LLM de ventas a producción sin timeouts ni plan B.

    - **Orden:** **3 → 2 → 4 → 1**
    - **3 (1.º):** cerrar la puerta pública con autenticación y *rate limit* es obligatorio, rápido y evita abusos o ataques inmediatos sobre el sistema expuesto.
    - **2 (2.º):** aislar el reentrenamiento protege la operación crítica actual evitando que actualizar el modelo tumbe o degrade `pedidos`.
    - **4 (3.º):** el LLM agrega valor comercial, pero **nunca** debe salir sin *timeouts* ni Plan B; hay que implementarlo con degradación segura después de blindar lo existente.
    - **1 (4.º):** partir un panel interno estable y de poco tráfico en 6 servicios no resuelve ningún problema actual y consume al equipo completo en complejidad innecesaria.

  c) Inventen *una* métrica que les diga «ya toca partir X del monolito»
  (no «porque está de moda»). Tiene que ser observable (tiempo, errores,
  despliegues, equipo…).

    - Cuando el módulo X cause que **más del 30 % de los despliegues semanales fallen o se bloqueen** por conflictos con otros módulos durante dos sprints seguidos, o cuando su carga eleve el **percentil 95 (p95) de latencia del resto del panel por encima de 1.5 s** y no pueda escalarse sin duplicar todo el monolito.

  d) Cierren con una frase propia (no copien el apunte) que capture:
  ¿microservicios son el objetivo o la herramienta?

    - «Los microservicios son una herramienta para aislar cambios, fallos y escalado donde ya existe fricción real; convertirlos en la meta solo multiplica las piezas que pueden romperse.»
