# Diagnóstico de código: Sabores del Barrio (Laravel)

**Alumno:** Cristian David Nuñez Cambron (`22120701`)

## Resumen

El repositorio `sabores/barrio` corre sobre Laravel 10, pero ignora el framework. Mezcla PHP procedimental (`mysqli_connect` dentro de vistas Blade) con controladores saturados y fallas graves de seguridad.

## Documentación falsa

- `documentacion/LEAME_ARQUITECTO.txt` describe un "Sistema de Nómina Ganadera v3.8 / Censo Bovino" y niega que existan tablas de restaurantes. El esquema `bd/sabores.sql`, las rutas y los controladores corresponden a una app de pedidos de comida.
- El mismo archivo afirma que todas las rutas usan middleware `auth` y Event Sourcing. En `routes/web.php` no hay un solo middleware aplicado ni rastro de Event Sourcing.

## Vulnerabilidades críticas

### Inyección SQL
Varios controladores y vistas concatenan datos HTTP crudos en consultas SQL:
- `LoginController.php` (línea 9): `SELECT id, rol, nombre FROM usuarios WHERE correo='$u' AND pass='$p'`. Permite iniciar sesión con `' OR '1'='1`.
- `MenuController.php` (línea 11): concatena `$rid` en `WHERE rest_id=$rid`.
- `PedidoController.php` (líneas 14, 35, 39, 44, 46, 47): inyecta IDs de platillos, montos y usuarios sin parámetros preparados.
- `ResenaController.php` (línea 10) y `RepartoController.php` (líneas 13, 14, 16): arman `INSERT` y `UPDATE` pegando strings de `$r`.
- `menu.blade.php`, `reporte.blade.php` y `resenas.blade.php`: ejecutan `mysqli_query` con `$_GET['rid']` sin sanitizar.

### Bypass de autenticación y cookies inseguras
- `HomeController.php` (líneas 7-9) y `RepartoController.php` (línea 7) ejecutan `if ($r->cookie('admin_bypass')) $r->session()->put('uid', 1);`. Cualquier cliente que mande esa cookie toma sesión de administrador.
- `LoginController.php` crea cookies con `setcookie()` nativo de PHP en lugar de las cookies cifradas de Laravel, sin banderas `HttpOnly`, `Secure` ni `SameSite`.

### IDOR y suplantación
- `PedidoController.php` (línea 7) lee `id_cliente` desde `$r->id_cliente` en vez de la sesión. Cualquier usuario puede levantar pedidos o gastar puntos de otro cliente.
- `HomeController.php` (línea 11) permite cambiar de usuario pasando `?u=ID` en la URL.

### Pagos, contraseñas, XSS y CSRF
- **Inyección XML en pagos:** `PedidoController.php` (línea 27) incrusta `$r->tarjeta` en una cadena XML sin escapar y valida el cobro con `strpos($resp, '<codigo>00</codigo>')` sobre cURL sin verificar SSL.
- **Contraseñas en texto plano:** `bd/sabores.sql` y `LoginController.php` guardan y comparan claves sin hash (por ejemplo `'123'`). Falta `Hash::make` y `Hash::check`.
- **XSS:** `home.blade.php` imprime `{!! $html !!}` sin escapar, y varias vistas usan `echo` en lugar de `{{ }}`.
- **CSRF:** Los formularios de `login.blade.php` y `menu.blade.php` omiten `@csrf`.

## Antipatrones de arquitectura

- **MVC roto:** `menu.blade.php`, `reporte.blade.php` y `resenas.blade.php` abren conexiones `mysqli_connect('127.0.0.1', 'root', 'password', 'sabores_db')` con credenciales en código. Por otro lado, `HomeController` y `MenuController` concatenan HTML y usan `echo`.
- **Front Controller casero:** `FrontController.php` intenta despachar rutas comparando strings (`$ruta === '/pedir'`). Laravel ya provee Front Controller con `public/index.php` y su Router.
- **God Method:** `PedidoController::guardar()` lee parámetros, consulta precios, calcula envío, arma el XML del banco, inserta en varias tablas, manda correo con `mail()` e imprime `<script>alert(...)</script>`.
- **Consultas N+1:** `HomeController.php` (líneas 14-17) y `reporte.blade.php` (líneas 6-9) lanzan un `SELECT` por cada iteración de un bucle.
- **Condición de carrera:** `PedidoController.php` (línea 45) obtiene el ID insertado con `SELECT MAX(id) i FROM pedidos`. Dos pedidos concurrentes se pisan el ID y corrompen `pedido_detalle`.
- **Sin transacciones ni validación:** Ningún flujo compuesto usa `DB::transaction()` ni `$request->validate()`. Además, `HomeController.php` lanza hasta 9 peticiones locales bloqueantes con `@file_get_contents('http://127.0.0.1/...')`.
- **Rutas desprotegidas:** `routes/web.php` deja abierto `RepartoController::cerrar()` y un endpoint viejo `/menu_old` sin middleware `auth`.

## Fallas en `bd/sabores.sql`

- `usuarios`, `restaurantes` y `platillos` carecen de `PRIMARY KEY` y `AUTO_INCREMENT`.
- No existen claves foráneas (`FOREIGN KEY`) entre `platillos`, `restaurantes`, `pedidos` y `pedido_detalle`.

## Resumen por archivo

| Archivo | Categoría | Hallazgo principal |
| :--- | :--- | :--- |
| `LEAME_ARQUITECTO.txt` | Documentación | Describe otro sistema y patrones inexistentes |
| `routes/web.php` | Arquitectura | Rutas sin `auth` y endpoint `/menu_old` expuesto |
| `Kernel.php` | Arquitectura | Middleware declarado pero sin uso en rutas |
| `FrontController.php` | Patrón | Duplica el enrutador nativo de Laravel |
| `HomeController.php` | Seguridad / Rendimiento | Backdoor `admin_bypass`, IDOR `?u=`, N+1, 9 `file_get_contents` |
| `LoginController.php` | Seguridad | SQLi, claves en texto plano, `setcookie` inseguro |
| `MenuController.php` | Seguridad / MVC | SQLi y salida con `echo` |
| `PedidoController.php` | Seguridad / Arquitectura | SQLi, IDOR, XML sin escapar, `MAX(id)`, God Method |
| `RepartoController.php` | Seguridad | SQLi y `cerrar()` sin autenticación |
| `ResenaController.php` | Seguridad | SQLi y suplantación de `uid` |
| `home.blade.php` | Seguridad | XSS con `{!! $html !!}` |
| `login.blade.php` | Seguridad | Falta `@csrf` |
| `menu.blade.php` | MVC / Seguridad | `mysqli_connect` con clave fija y SQLi |
| `reporte.blade.php` | MVC / Rendimiento | `mysqli_connect` y N+1 en vista |
| `resenas.blade.php` | MVC / Seguridad | `mysqli_connect` y SQLi en vista |
| `reparto.blade.php` | Vista | HTML incompleto sin layout |
| `bd/sabores.sql` | Base de datos | Sin `PRIMARY KEY`, `AUTO_INCREMENT` ni `FOREIGN KEY` |

## Correcciones prioritarias

1. Reemplazar `mysqli` y SQL concatenado por Eloquent o Query Builder con bindings.
2. Quitar `admin_bypass`, usar `Auth::attempt()` con `Hash::make` y proteger rutas con `Route::middleware('auth')`.
3. Validar entradas con `$request->validate()` y envolver la creación de pedidos en `DB::transaction()` usando `insertGetId()` o Eloquent `create()`.
4. Sacar toda consulta y lógica de las vistas Blade, escapar salidas con `{{ }}` y agregar `@csrf` a cada formulario.
5. Corregir `bd/sabores.sql` con llaves primarias autoincrementales y foráneas.
