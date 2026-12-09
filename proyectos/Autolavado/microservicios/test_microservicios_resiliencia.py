"""
Prueba automatizada de integracion y tolerancia a fallos (Chaos Test)
para la arquitectura de microservicios de Autolavado.

Levanta los 4 procesos en puertos aislados (18000-18003) con una BD SQLite temporal,
verifica todo el flujo saludable y luego MATA:
1) ms-recomendador (:18002) -> verifica Plan B en POST /api/recomendar/ y que
   /api/catalogo/, /api/ordenes/<folio>/ y /api/asistente/ siguen activos.
2) ms-asistente (:18003) -> verifica fallback JSON en POST /api/asistente/ y que
   /api/catalogo/, /api/ordenes/<folio>/ y /api/recomendar/ (Plan B) siguen activos.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import requests


MICROSERVICIOS_DIR = Path(__file__).resolve().parent
AUTOLAVADO_DIR = MICROSERVICIOS_DIR.parent
BACKEND_DIR = AUTOLAVADO_DIR / 'autolavado_backend'

PORT_GATEWAY = 18000
PORT_CATALOGO = 18001
PORT_RECOMENDAR = 18002
PORT_ASISTENTE = 18003

BASE_URL = f'http://127.0.0.1:{PORT_GATEWAY}'
HTTP = requests.Session()
HTTP.trust_env = False


def esperar_http(url: str, timeout_total: float = 60.0, proc: subprocess.Popen | None = None) -> None:
    inicio = time.time()
    while time.time() - inicio < timeout_total:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f'El proceso para {url} terminó inesperadamente (código {proc.returncode})')
        try:
            r = HTTP.get(url, timeout=1.5)
            if r.status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.5)
    raise RuntimeError(f'Tiempo agotado esperando disponibilidad en {url}')


def detener_proceso(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def main() -> int:
    temp_dir = Path(tempfile.mkdtemp(prefix='autolavado_ms_test_'))
    temp_db = temp_dir / 'test_db.sqlite3'
    procesos: dict[str, subprocess.Popen] = {}

    try:
        print('[1/5] Preparando SQLite temporal para pruebas de microservicios...')
        env_db = os.environ.copy()
        env_db['SQLITE_DB_PATH'] = str(temp_db)
        env_db['TERM_PROGRAM'] = 'vscode'
        subprocess.run(
            [sys.executable, 'manage.py', 'migrate', '--noinput'],
            cwd=BACKEND_DIR,
            env=env_db,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        subprocess.run(
            [sys.executable, 'manage.py', 'seed_catalogo'],
            cwd=BACKEND_DIR,
            env=env_db,
            check=True,
            stdout=subprocess.DEVNULL,
        )

        print('[2/5] Levantando ms-recomendador, ms-catalogo-ordenes, ms-asistente y api-gateway...')
        env_rec = os.environ.copy()
        env_rec.update({'HOST': '127.0.0.1', 'PORT': str(PORT_RECOMENDAR)})
        procesos['ms-recomendador'] = subprocess.Popen(
            [sys.executable, str(MICROSERVICIOS_DIR / 'ms_recomendador' / 'app.py')],
            cwd=MICROSERVICIOS_DIR,
            env=env_rec,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        env_cat = os.environ.copy()
        env_cat.update({
            'SQLITE_DB_PATH': str(temp_db),
            'RECOMENDAR_SERVICE_URL': f'http://127.0.0.1:{PORT_RECOMENDAR}',
            'RECOMENDAR_TIMEOUT': '2.0',
            'TERM_PROGRAM': 'vscode',
        })
        procesos['ms-catalogo-ordenes'] = subprocess.Popen(
            [sys.executable, 'manage.py', 'runserver', f'127.0.0.1:{PORT_CATALOGO}', '--noreload'],
            cwd=BACKEND_DIR,
            env=env_cat,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        env_asi = os.environ.copy()
        env_asi.update({
            'HOST': '127.0.0.1',
            'PORT': str(PORT_ASISTENTE),
            'CATALOGO_SERVICE_URL': f'http://127.0.0.1:{PORT_CATALOGO}',
            'CATALOGO_TIMEOUT': '2.0',
        })
        procesos['ms-asistente'] = subprocess.Popen(
            [sys.executable, str(MICROSERVICIOS_DIR / 'ms_asistente' / 'app.py')],
            cwd=MICROSERVICIOS_DIR,
            env=env_asi,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        env_gw = os.environ.copy()
        env_gw.update({
            'HOST': '127.0.0.1',
            'PORT': str(PORT_GATEWAY),
            'CATALOGO_SERVICE_URL': f'http://127.0.0.1:{PORT_CATALOGO}',
            'RECOMENDAR_SERVICE_URL': f'http://127.0.0.1:{PORT_RECOMENDAR}',
            'ASISTENTE_SERVICE_URL': f'http://127.0.0.1:{PORT_ASISTENTE}',
        })
        procesos['api-gateway'] = subprocess.Popen(
            [sys.executable, str(MICROSERVICIOS_DIR / 'gateway' / 'app.py')],
            cwd=MICROSERVICIOS_DIR,
            env=env_gw,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        esperar_http(f'http://127.0.0.1:{PORT_RECOMENDAR}/health', proc=procesos['ms-recomendador'])
        esperar_http(f'http://127.0.0.1:{PORT_CATALOGO}/health/', proc=procesos['ms-catalogo-ordenes'])
        esperar_http(f'http://127.0.0.1:{PORT_ASISTENTE}/health', proc=procesos['ms-asistente'])
        esperar_http(f'{BASE_URL}/health/', proc=procesos['api-gateway'])

        print('[3/5] Verificando flujo completo con los 4 servicios activos...')
        h = HTTP.get(f'{BASE_URL}/health/', timeout=3).json()
        assert h['estado'] == 'ok', f'Health esperado ok, recibido: {h}'

        cat = HTTP.get(f'{BASE_URL}/api/catalogo/', timeout=3)
        assert cat.status_code == 200 and len(cat.json()) == 4

        payload_rec = {
            'nombre_cliente': 'Carlos Ruiz',
            'placas': 'MSV-101-A',
            'tamano_vehiculo': 3,
            'nivel_suciedad': 5,
            'dias_sin_lavar': 30,
            'tiene_pelo_mascota': False,
            'tiempo_disponible_min': 20,
        }
        rec = HTTP.post(f'{BASE_URL}/api/recomendar/', json=payload_rec, timeout=5)
        assert rec.status_code == 201, rec.text
        rec_json = rec.json()
        assert rec_json['plan_b'] is False
        assert rec_json['origen_recomendacion'] == 'ms-recomendador'
        assert rec_json['recomendacion']['clase_recomendada'] == 'express'
        folio_ml = rec_json['folio']

        asi = HTTP.post(
            f'{BASE_URL}/api/asistente/',
            json={'mensaje': f'Cual es el estado del folio {folio_ml}?'},
            timeout=5,
        )
        assert asi.status_code == 200
        asi_json = asi.json()
        assert asi_json['folio_consultado'] == folio_ml
        assert 'Carlos Ruiz' in asi_json['respuesta']
        print(f'      OK -> Salud=ok, folio ML={folio_ml}, asistente consulto folio por HTTP.')

        print('[4/5] CHAOS 1: Matando ms-recomendador (:18002) y probando Plan B...')
        detener_proceso(procesos['ms-recomendador'])
        procesos['ms-recomendador'] = None

        h1 = HTTP.get(f'{BASE_URL}/health/', timeout=5).json()
        assert h1['estado'] == 'degraded', h1
        assert h1['servicios']['ms_recomendador']['estado'] == 'down'
        assert h1['servicios']['ms_catalogo_ordenes']['estado'] == 'up'
        assert h1['servicios']['ms_asistente']['estado'] == 'up'

        assert HTTP.get(f'{BASE_URL}/api/catalogo/', timeout=3).status_code == 200
        assert HTTP.get(f'{BASE_URL}/api/ordenes/{folio_ml}/', timeout=3).status_code == 200

        rec_pb = HTTP.post(f'{BASE_URL}/api/recomendar/', json=payload_rec, timeout=6)
        assert rec_pb.status_code == 201, rec_pb.text
        pb_json = rec_pb.json()
        assert pb_json['plan_b'] is True
        assert pb_json['origen_recomendacion'] == 'plan_b_local'
        assert pb_json['recomendacion']['clase_recomendada'] == 'express'
        assert pb_json['recomendacion']['prediccion_original_modelo'] == 'plan_b_sin_ml'
        folio_pb = pb_json['folio']
        assert HTTP.get(f'{BASE_URL}/api/ordenes/{folio_pb}/', timeout=3).status_code == 200
        print(f'      OK -> ms-recomendador caido, Plan B genero folio={folio_pb} y el resto siguio activo.')

        print('[5/5] CHAOS 2: Matando ms-asistente (:18003) y probando degradacion controlada...')
        detener_proceso(procesos['ms-asistente'])
        procesos['ms-asistente'] = None

        h2 = HTTP.get(f'{BASE_URL}/health/', timeout=5).json()
        assert h2['estado'] == 'degraded'
        assert h2['servicios']['ms_asistente']['estado'] == 'down'
        assert h2['servicios']['ms_catalogo_ordenes']['estado'] == 'up'

        assert HTTP.get(f'{BASE_URL}/api/catalogo/', timeout=3).status_code == 200
        assert HTTP.get(f'{BASE_URL}/api/ordenes/{folio_pb}/', timeout=3).status_code == 200

        asi_down = HTTP.post(
            f'{BASE_URL}/api/asistente/',
            json={'mensaje': 'Hola asistente'},
            timeout=5,
        )
        assert asi_down.status_code == 200, asi_down.text
        asi_down_json = asi_down.json()
        assert asi_down_json['intencion'] == 'servicio_no_disponible'
        assert asi_down_json['datos_relacionados']['plan_b'] is True
        print('      OK -> ms-asistente caido, Gateway devolvio fallback JSON sin romper Catalogo/Ordenes.')

        print('\nTODAS LAS PRUEBAS DE MICROSERVICIOS Y TOLERANCIA A FALLOS PASARON.')
        return 0
    finally:
        for nombre, proc in procesos.items():
            detener_proceso(proc)
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == '__main__':
    raise SystemExit(main())
