import { test, expect, Locator, Page, TestInfo } from '@playwright/test';
import fs from 'fs';
import path from 'path';

const API_URL = process.env.API_URL || 'http://127.0.0.1:8000';
const APP_URL = process.env.APP_URL || 'http://localhost:8080';
const EVIDENCIAS_DIR = path.resolve(__dirname, 'evidencias');

/**
 * Guarda una captura PNG en e2e/evidencias/ y la adjunta al reporte HTML de Playwright.
 */
async function guardarCaptura(page: Page, testInfo: TestInfo, nombre: string) {
  fs.mkdirSync(EVIDENCIAS_DIR, { recursive: true });
  const ruta = path.join(EVIDENCIAS_DIR, `${nombre}.png`);
  await page.screenshot({ path: ruta, fullPage: true });
  await testInfo.attach(nombre, { path: ruta, contentType: 'image/png' });
}

/**
 * En Flutter Web, el lienzo <flt-glass-pane> intercepta el hit-testing de los nodos
 * de accesibilidad (<flt-semantics>). Esperar visibilidad primero y usar `force: true`
 * evita que `locator.click()` agote el timeout esperando estabilidad de puntero.
 */
async function clickFlutter(page: Page, locator: Locator) {
  await locator.waitFor({ state: 'visible', timeout: 15000 });
  const viewport = page.viewportSize() || { width: 1280, height: 720 };
  for (let i = 0; i < 5; i++) {
    const box = await locator.boundingBox();
    if (!box) break;
    if (box.y >= 0 && box.y + box.height <= viewport.height) {
      break;
    }
    const deltaY = box.y < 0 ? box.y - 120 : box.y + box.height - viewport.height + 120;
    await page.mouse.move(viewport.width / 2, viewport.height / 2);
    await page.mouse.wheel(0, deltaY);
    await page.waitForTimeout(150);
  }
  await locator.scrollIntoViewIfNeeded();
  await locator.click({ force: true });
}

/**
 * Flutter Web expone textos estáticos tanto en `textContent` como en `aria-label`
 * de `<flt-semantics>`. Combinar ambos garantiza compatibilidad.
 */
function flutterLabel(page: Page, texto: string): Locator {
  return page
    .getByText(texto)
    .or(page.locator(`[aria-label*="${texto}"]`))
    .first();
}

test.describe('Autolavado — Pruebas API REST (Django)', () => {
  test('Proyecto 1: Catálogo, búsqueda ?q=, recomendación Regla 1 y consulta por folio', async ({ request }) => {
    // 1. Listar los 4 paquetes del catálogo
    const catResp = await request.get(`${API_URL}/api/catalogo/`);
    expect(catResp.status()).toBe(200);
    const paquetes = await catResp.json();
    expect(paquetes).toHaveLength(4);

    // 2. Filtrar catálogo con ?q=encerado
    const filtroResp = await request.get(`${API_URL}/api/catalogo/?q=encerado`);
    expect(filtroResp.status()).toBe(200);
    const filtrados = await filtroResp.json();
    expect(filtrados).toHaveLength(1);
    expect(filtrados[0].codigo).toBe('premium_completo');

    // 3. Crear orden con ReglaTiempoLimiteStrategy (< 30 min -> express)
    const recResp = await request.post(`${API_URL}/api/recomendar/`, {
      data: {
        nombre_cliente: 'Juan Perez',
        placas: 'ABC-123-A',
        tamano_vehiculo: 3,
        nivel_suciedad: 5,
        dias_sin_lavar: 35,
        tiene_pelo_mascota: false,
        tiempo_disponible_min: 20,
      },
    });
    expect(recResp.status()).toBe(201);
    const orden = await recResp.json();
    expect(orden.folio).toMatch(/^LAV-[A-Z0-9]{6}$/);
    expect(orden.recomendacion.prediccion_original_modelo).toBe('premium_completo');
    expect(orden.recomendacion.clase_recomendada).toBe('express');
    expect(orden.recomendacion.corregido_por_reglas).toBe(true);
    expect(orden.paquete_detalle.codigo).toBe('express');

    // 4. Consultar la orden recién creada por folio y un folio inexistente
    const folioResp = await request.get(`${API_URL}/api/ordenes/${orden.folio}/`);
    expect(folioResp.status()).toBe(200);
    const folioData = await folioResp.json();
    expect(folioData.folio).toBe(orden.folio);

    const noExisteResp = await request.get(`${API_URL}/api/ordenes/LAV-000000/`);
    expect(noExisteResp.status()).toBe(404);
  });

  test('Proyecto 2: Asistente Inteligente (saludo, catálogo, folio, recomendar y fuera de dominio)', async ({ request }) => {
    // 1. Saludo
    const saludoResp = await request.post(`${API_URL}/api/asistente/`, {
      data: { mensaje: 'Hola buenos dias, que puedes hacer por mi?' },
    });
    expect(saludoResp.status()).toBe(200);
    const saludo = await saludoResp.json();
    expect(saludo.intencion).toBe('saludo_ayuda');
    expect(saludo.accion_sugerida).toBeNull();

    // 2. Consulta de catálogo con precios vivos
    const catResp = await request.post(`${API_URL}/api/asistente/`, {
      data: { mensaje: 'Cuales son los precios y duracion de los paquetes?' },
    });
    expect(catResp.status()).toBe(200);
    const cat = await catResp.json();
    expect(cat.intencion).toBe('consulta_catalogo');
    expect(cat.accion_sugerida).toBe('catalogo');
    expect(cat.datos_relacionados.paquetes).toHaveLength(4);

    // 3. Consulta de folio seed LAV-8F3A12
    const folioResp = await request.post(`${API_URL}/api/asistente/`, {
      data: { mensaje: 'Cual es el estado del folio LAV-8F3A12?' },
    });
    expect(folioResp.status()).toBe(200);
    const folio = await folioResp.json();
    expect(folio.intencion).toBe('consulta_folio');
    expect(folio.folio_consultado).toBe('LAV-8F3A12');
    expect(folio.accion_sugerida).toBe('consulta_folio');

    // 4. Solicitar recomendación (no inventa paquete, remite a /api/recomendar/)
    const recResp = await request.post(`${API_URL}/api/asistente/`, {
      data: { mensaje: 'Que paquete de lavado me recomiendas para mi camioneta?' },
    });
    expect(recResp.status()).toBe(200);
    const rec = await recResp.json();
    expect(rec.intencion).toBe('solicitar_recomendacion');
    expect(rec.accion_sugerida).toBe('recomendar');

    // 5. Fuera de dominio
    const fueraResp = await request.post(`${API_URL}/api/asistente/`, {
      data: { mensaje: 'Como va a estar el clima hoy y va a llover?' },
    });
    expect(fueraResp.status()).toBe(200);
    const fuera = await fueraResp.json();
    expect(fuera.intencion).toBe('fuera_de_dominio');
    expect(fuera.accion_sugerida).toBeNull();
  });
});

test.describe('Autolavado — Pruebas UI End-to-End (Flutter Web)', () => {
  test.beforeEach(async ({ page }) => {
    test.setTimeout(60_000);
    await page.goto(APP_URL);
    // Activar el árbol de accesibilidad (semantics) de Flutter Web sin depender del viewport
    const semanticsPlaceholder = page.locator('flt-semantics-placeholder');
    await semanticsPlaceholder.waitFor({ state: 'attached', timeout: 25000 });
    await semanticsPlaceholder.dispatchEvent('click');
    await page.locator('flt-semantics-host').waitFor({ state: 'attached', timeout: 15000 });
  });

  test('Proyecto 1: Catálogo, búsqueda y generación de orden con Regla 1', async ({ page }, testInfo) => {
    // 1. Verificar carga del catálogo
    const btnExpress = page.getByRole('button', { name: /Lavado Express Exterior/ });
    const btnPremium = page.getByRole('button', { name: /Paquete Premium Completo/ });
    await expect(btnExpress).toBeVisible({ timeout: 15000 });
    await expect(btnPremium).toBeVisible();
    await guardarCaptura(page, testInfo, '01_catalogo_completo');

    // 2. Filtrar por "encerado" usando el input y el botón Buscar (esperando respuesta HTTP)
    const searchBox = page.getByRole('textbox', { name: /Buscar paquete/i });
    await clickFlutter(page, searchBox);
    await searchBox.fill('encerado');

    await Promise.all([
      page.waitForResponse(
        (resp) => resp.url().includes('/api/catalogo/?q=encerado') && resp.status() === 200
      ),
      clickFlutter(page, page.getByRole('button', { name: 'Buscar' })),
    ]);

    await expect(btnPremium).toBeVisible();
    await expect(btnExpress).toBeHidden();
    await guardarCaptura(page, testInfo, '02_catalogo_busqueda_encerado');

    // 3. Ir a Recomendar, autollenar Regla 1 y registrar orden
    await clickFlutter(page, page.getByRole('tab', { name: 'Recomendar' }));
    await clickFlutter(page, page.getByRole('checkbox', { name: 'Regla 1: SUV Lodo Extremo + 20 min' }));
    await guardarCaptura(page, testInfo, '03_formulario_regla1');

    await Promise.all([
      page.waitForResponse(
        (resp) => resp.url().includes('/api/recomendar/') && resp.status() === 201
      ),
      clickFlutter(page, page.getByRole('button', { name: 'Obtener Recomendación y Registrar Orden' })),
    ]);

    // 4. Verificar pantalla de confirmación
    await expect(
      page.getByRole('heading', { name: /Orden Confirmada • LAV-[A-Z0-9]{6}/ })
    ).toBeVisible({ timeout: 15000 });
    await expect(
      flutterLabel(page, 'DECISIÓN CORREGIDA POR REGLA DE NEGOCIO')
    ).toBeVisible();
    await expect(
      flutterLabel(page, 'Ranking de Probabilidades del Modelo (.joblib)')
    ).toBeVisible();
    await guardarCaptura(page, testInfo, '04_confirmacion_regla_strategy');

    // 5. Regresar a la pantalla principal
    await clickFlutter(page, page.getByRole('button', { name: /Back|Atrás/i }));
    await expect(flutterLabel(page, '1. Datos del Cliente y Vehículo')).toBeVisible();
  });

  test('Proyecto 1 y 2: Consultar Folio y Chat del Asistente con navegación sugerida', async ({ page }, testInfo) => {
    // 1. Consultar Folio existente (LAV-8F3A12) y folio inexistente (LAV-000000)
    await clickFlutter(page, page.getByRole('tab', { name: 'Consultar Folio' }));

    await Promise.all([
      page.waitForResponse(
        (resp) => resp.url().includes('/api/ordenes/LAV-8F3A12/') && resp.status() === 200
      ),
      clickFlutter(page, page.getByRole('checkbox', { name: 'LAV-8F3A12' }).first()),
    ]);

    await expect(flutterLabel(page, 'Juan Pérez')).toBeVisible({ timeout: 10000 });
    await expect(flutterLabel(page, 'Lavado Express Exterior')).toBeVisible();
    await guardarCaptura(page, testInfo, '05_consulta_folio_valido');

    const folioInput = page.getByRole('textbox', { name: /Folio de Orden/i });
    await clickFlutter(page, folioInput);
    await folioInput.fill('LAV-000000');

    await Promise.all([
      page.waitForResponse(
        (resp) => resp.url().includes('/api/ordenes/LAV-000000/') && resp.status() === 404
      ),
      clickFlutter(page, page.getByRole('button', { name: 'Consultar' })),
    ]);

    await expect(
      flutterLabel(page, 'No existe ninguna orden registrada con el folio')
    ).toBeVisible({ timeout: 10000 });
    await guardarCaptura(page, testInfo, '06_consulta_folio_inexistente');

    // 2. Ir al Asistente, probar recomendación y navegar desde el botón sugerido
    await clickFlutter(page, page.getByRole('tab', { name: 'Asistente' }));

    await Promise.all([
      page.waitForResponse(
        (resp) => resp.url().includes('/api/asistente/') && resp.status() === 200
      ),
      clickFlutter(page, page.getByRole('checkbox', { name: 'Pedir recomendación' })),
    ]);

    await expect(flutterLabel(page, 'solicitar_recomendacion')).toBeVisible({ timeout: 10000 });
    await guardarCaptura(page, testInfo, '07_asistente_chat_recomendacion');

    await clickFlutter(page, page.getByRole('button', { name: 'Ir al Recomendador' }));
    await expect(flutterLabel(page, '1. Datos del Cliente y Vehículo')).toBeVisible();
    await guardarCaptura(page, testInfo, '08_asistente_navegacion_recomendador');
  });
});
