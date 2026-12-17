# Examen Diagnostico 2
## Cristian David Nuñez Cambron 22120701

1. Metodologías: ¿Cuál es la diferencia principal entre una metodología de desarrollo tradicional (como Cascada) y una metodología ágil (como Scrum) frente a los cambios en los requisitos?
	- En Cascada los requisitos se cierran desde el inicio y cada fase depende de la anterior, por lo que incorporar cambios tardíos suele resultar costoso y lento. En Scrum se trabaja por iteraciones cortas (*sprints*) con entregas incrementales y retroalimentación constante, lo que permite ajustar prioridades y absorber cambios sin rehacer todo el proyecto.

2. Requerimientos: Explica la diferencia entre requerimientos funcionales y no funcionales, dando un ejemplo de cada uno aplicable a una plataforma web.
	- **Funcionales:** describen qué debe hacer el sistema para el usuario (reglas y acciones concretas). *Ejemplo:* permitir filtrar productos por categoría y generar un pedido con folio único.
	- **No funcionales:** definen atributos de calidad, rendimiento, seguridad o disponibilidad bajo los cuales opera el sistema. *Ejemplo:* responder en menos de 500 ms con 500 usuarios concurrentes y cifrar todo el tráfico mediante HTTPS.

3. Arquitectura: Describe el modelo Cliente-Servidor y explica  brevemente cómo se comunican el frontend y el backend en una aplicación  web moderna. 
	- El cliente (navegador o app móvil) gestiona la interfaz y la interacción del usuario, mientras que el servidor concentra la lógica de negocio, la autenticación y el acceso a los datos. En una aplicación web moderna, el frontend envía peticiones HTTP/HTTPS (por ejemplo con `fetch` o Axios) hacia los endpoints del backend y recibe respuestas estructuradas, normalmente en formato JSON, para actualizar la vista sin recargar toda la página.

4. Bases de Datos: ¿En qué escenarios recomendarías utilizar una base de datos relacional (SQL) frente a una no relacional (NoSQL) para el almacenamiento de datos en una aplicación?
	- **SQL:** cuando el modelo de datos tiene un esquema bien definido, relaciones claras entre entidades y se requieren transacciones ACID e integridad referencial estricta (como pedidos, pagos, inventario o sistemas bancarios).
	- **NoSQL:** cuando los datos tienen estructura variable o semiestructurada, se manejan grandes volúmenes con alta velocidad de escritura/lectura o se busca escalamiento horizontal sencillo (como sesiones en caché, catálogos heterogéneos, telemetría o registros de actividad).

5. APIs: ¿Qué es una API REST y qué papel fundamental juega en la integración entre una aplicación móvil y los servidores (backend)?
	- Es una interfaz de comunicación sobre HTTP que modela la información como recursos identificados por URLs y manipulados con verbos estándar (`GET`, `POST`, `PUT`/`PATCH`, `DELETE`) de forma *stateless*. En una app móvil funciona como el contrato desacoplado vía JSON que permite consumir datos y ejecutar operaciones sin exponer la base de datos ni duplicar la lógica de negocio dentro del teléfono.

6. Control de Versiones: Explica la importancia de utilizar Git en un equipo de desarrollo de software y describe brevemente qué es un "merge conflict" (conflicto de fusión).
	- Git permite mantener un historial trazable de cambios, trabajar en paralelo mediante ramas independientes sin sobrescribir el trabajo de otros integrantes y revertir errores con rapidez si algo falla.
	- Un *merge conflict* ocurre cuando se intenta fusionar dos ramas que modificaron las mismas líneas de un mismo archivo (o una eliminó un archivo que la otra editó). Al no poder decidir automáticamente qué versión prevalece, Git pausa la fusión y marca ambas partes para que el desarrollador elija la combinación correcta de forma manual.

7. Pruebas: ¿Qué son las pruebas unitarias (unit testing) y por qué son cruciales para asegurar la calidad del software antes de su paso a producción? 
	- Son pruebas automatizadas enfocadas en verificar de manera aislada el comportamiento de una unidad mínima de código (una función, método o clase) frente a entradas conocidas y casos límite. Son cruciales antes de producción porque detectan errores de lógica de forma temprana, evitan regresiones cuando se modifica o refactoriza el código y reducen el costo de corregir fallos.

8. POO: Define los conceptos de encapsulamiento y polimorfismo de la Programación Orientada a Objetos, y menciona cómo ayudan a crear un código más mantenible. 
	- **Encapsulamiento:** oculta el estado interno de un objeto y expone únicamente métodos controlados para interactuar con él; protege la integridad de los datos y permite cambiar la implementación interna sin romper el resto del código.
	- **Polimorfismo:** permite que objetos de distintas clases respondan de forma particular a una misma interfaz o método; evita cadenas extensas de condicionales (`if`/`switch`) y facilita agregar nuevas variantes sin alterar la lógica que las consume.

9. Patrones de Diseño: ¿Qué es el patrón de arquitectura Modelo-Vista-Controlador (MVC) y cómo ayuda a organizar el código en el desarrollo de software?
	- Es un patrón que separa la aplicación en tres responsabilidades: **Modelo** (datos, reglas de negocio y persistencia), **Vista** (presentación hacia el usuario) y **Controlador** (recibe la petición, coordina al Modelo y selecciona la respuesta o Vista). Esta separación evita mezclar consultas a base de datos con código de interfaz y facilita probar y mantener cada capa por separado.

10. Seguridad: Explica la diferencia técnica entre "autenticación" y "autorización" en el contexto de seguridad de una aplicación.
	- **Autenticación:** proceso que verifica la identidad del usuario (mediante contraseña, token JWT, OAuth o biometría) para saber *quién es* (si falla, corresponde `401 Unauthorized`).
	- **Autorización:** proceso posterior que comprueba qué permisos, roles o recursos tiene habilitado utilizar ese usuario ya autenticado (si no tiene acceso, corresponde `403 Forbidden`).
