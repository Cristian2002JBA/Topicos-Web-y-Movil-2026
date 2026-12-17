# Análisis del Dataset y del Modelo de Transporte

**Alumno:** Cristian David Nuñez Cambron (`22120701`)  
**Dataset:** `proyectos/dataset-medios/envios_medios.csv` (10,000 envíos)  
**Modelo:** `proyectos/dataset-medios/modelo_medios.joblib` (Árbol de decisión, exactitud 92.1%)

---

## Actividad 1: El retrato del dataset

### Predicción
- Con lluvia dominaría la camioneta para proteger el paquete.
- En el centro dominaría la bicicleta por distancias cortas.
- La distancia máxima de bicicleta sería 7 km y habría 0 envíos violando reglas.

### Resultados

**Por clima (%):**

| Clima | Bicicleta | Camioneta | Dron | Moto |
| :--- | ---: | ---: | ---: | ---: |
| Despejado | 32.84% | 16.57% | 13.52% | 37.07% |
| Lluvia | 8.49% | 16.68% | 0.00% | **74.83%** |
| Viento fuerte | 31.69% | 18.41% | 0.00% | 49.90% |

**Por zona (%):**

| Zona | Bicicleta | Camioneta | Dron | Moto |
| :--- | ---: | ---: | ---: | ---: |
| Centro | **58.45%** | 13.52% | 0.00% | 28.03% |
| Periferia | 0.88% | 13.98% | 12.61% | 72.53% |
| Residencial | 26.20% | 14.62% | 17.30% | 41.89% |
| Rural | 0.00% | 40.80% | 0.00% | 59.20% |

- **Límites reales observados:** Bicicleta hasta `7.00 km` y `39.70 L`; Dron hasta `14.99 km` y `11.98 L`; Moto hasta `39.90 km` y `89.99 L`; Camioneta hasta `59.12 km` y `400.57 L`.
- **Bicicleta en periferia:** Solo 18 envíos (0.88%), porque el 97.75% de los envíos a periferia supera los 7 km.
- **Reglas rotas en el CSV:** `0 / 10,000`.
- **Camionetas en viajes < 2 km:** 107 envíos; 95 (88.8%) se justifican por cadena de frío (36), sobrepeso > 25 kg (47) o volumen > 90 L (61); 12 se asignaron por costo, lluvia o el 3% de ruido del generador.

### Explicación y conclusión
Con lluvia gana la moto (74.83%), no la camioneta: el dron queda bloqueado y la bicicleta recibe penalización, pero la camioneta sigue siendo cara en tarifa base y por kilómetro. El ruido del 3% solo intercambia entre medios válidos, por eso nunca aparecen violaciones a `es_posible()`.

---

## Actividad 2: La hora y el dron

### Predicción
Habría 0 drones de madrugada y el árbol mejoraría su exactitud nocturna al recibir una columna binaria `es_noche`.

### Resultados
- **Drones a las 3:00:** `0`.
- **Horas sin drones:** `[0, 1, 2, 3, 4, 5, 21, 22, 23]`.
- **Distribución día vs noche:** 1,053 envíos nocturnos (10.5%) y 8,947 diurnos.
- **Transición 19:00 a 21:00:**

| Hora | Bicicleta | Moto | Camioneta | Dron |
| ---: | ---: | ---: | ---: | ---: |
| 19 | 166 | 199 | 78 | 45 |
| 20 | 115 | 160 | 72 | 35 |
| 21 | 20 | 240 | 58 | 0 |

- **Gráfica generada:** `distribucion_horas.svg`
- **Impacto de `es_noche`:**
  - Exactitud global: `92.10%` (base) -> `92.95%` (+0.85%).
  - Exactitud en envíos nocturnos: `81.74%` (base) -> `94.06%` (+12.32%).

### Explicación y conclusión
A las 21:00 el dron cae a cero y la bicicleta se desploma de 115 a 20, transfiriendo casi todo el volumen a moto (240). Al árbol de profundidad 8 le cuesta partir la noche porque ocupa dos cortes separados (`hora_salida < 6` y `hora_salida >= 21`). Darle `es_noche` resuelve ambos extremos en un solo nodo y sube la exactitud nocturna 12 puntos.

---

## Actividad 3: Anatomía de los errores

### Predicción
La mayor confusión sería entre vecinos operativos (moto y bicicleta) y casi ningún error entre extremos (bicicleta vs camioneta).

### Resultados
Sobre 2,000 envíos de prueba: **1,842 aciertos (92.1%)** y **158 errores (7.9%)**.

| Real -> Predicho | Envíos | % del total de errores |
| :--- | ---: | ---: |
| `moto -> bicicleta` | 46 | 29.1% |
| `camioneta -> moto` | 32 | 20.3% |
| `moto -> dron` | 29 | 18.4% |
| `bicicleta -> moto` | 20 | 12.7% |
| `dron -> bicicleta` | 18 | 11.4% |
| `camioneta -> bicicleta` | 9 | 5.7% |
| `camioneta -> dron` | 4 | 2.5% |

- **`moto -> dron` (29 errores):** 26 ocurren de noche (89.7%) y **los 26 los bloquea `es_posible()`**. Solo 3 son físicamente viables para dron.
- **`moto -> bicicleta` (46 errores):** Distancia máxima `6.89 km` (ninguno excede 7 km). Donde más divergen respecto a las bicicletas acertadas es en lluvia (`23.91%` en el error vs `2.04%` en aciertos) y fragilidad (`34.78%` vs `28.57%`).

### Explicación y conclusión
El árbol respeta los límites de distancia (`<= 7 km`), pero falla en fronteras suaves donde el clima o la noche penalizan un vehículo. Combinar el árbol con el filtro `es_posible()` elimina casi el 90% de los falsos positivos peligrosos hacia dron.

---

## Actividad 4: Importancia de columnas y ablación

### Predicción
`distancia_km`, `peso_kg`, `volumen_l` y `clima` concentrarían la mayor importancia; las medidas de la caja (`largo`, `ancho`, `alto`) aportarían poco al estar resumidas en `volumen_l`.

### Resultados

**Top importancias en el árbol:**
- `distancia_km`: `0.3220`
- `volumen_l`: `0.1929`
- `clima`: `0.1438`
- `refrigerado`: `0.1313`
- `peso_kg`: `0.1263`
- `hora_salida`: `0.0587`
- `fragil`: `0.0199`
- `zona_destino`: `0.0000`

**Ablación (exactitud base `92.10%`):**

| Columna eliminada | Exactitud | Delta |
| :--- | ---: | ---: |
| `distancia_km` | 79.30% | -12.80% |
| `clima` | 84.45% | -7.65% |
| `refrigerado` | 87.85% | -4.25% |
| `hora_salida` | 89.10% | -3.00% |
| `peso_kg` | 90.40% | -1.70% |
| `volumen_l` | 90.60% | -1.50% |
| `fragil` | 91.55% | -0.55% |
| `largo_cm` / `ancho_cm` / `alto_cm` | 92.05% | -0.05% |
| `valor_declarado_mxn` / `zona_destino` / `trafico` | 92.10% | +0.00% |
| `prioridad` | 92.15% | +0.05% |

### Explicación y conclusión
`zona_destino` sale con importancia `0.0000` porque `distancia_km` absorbe su señal: las zonas rurales arrancan en 15 km y el centro rara vez pasa de 6 km. Aun así, `zona_destino` no se debe borrar del sistema porque `reglas.py` la usa para prohibir drones en el centro y bicicletas en zona rural.

---

## Actividad 5: Balanceo del dataset y fuga de datos

### Predicción
Balancear subiría el recall de dron a costa de perder precisión y disparar sugerencias imposibles. Duplicar filas antes de `train_test_split` inflaría las métricas de forma falsa.

### Resultados

| Estrategia | Envíos train | Exactitud | Precision dron | Recall dron | Predice dron | Sugerencias imposibles |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sin balancear | 8,000 | **92.1%** | 0.839 | 0.905 | 205 | 31 |
| Submuestreo | 3,032 | 89.8% | 0.889 | 0.932 | 199 | 29 |
| Sobremuestreo | 10,905 | 90.0% | 0.728 | 1.000 | 261 | 54 |
| `class_weight='balanced'` | 8,000 | 90.2% | 0.766 | 1.000 | 248 | 35 |
| Trampa (leakage) | 11,200 | 93.4% | 0.948 | 0.994 | 1,038 | 43 |

### Explicación y conclusión
- **No conviene balancear este dataset.** El 9.5% de drones refleja la proporción real del negocio. Sobremuestrear o usar `class_weight='balanced'` fuerza al árbol a sobrepredecir dron (248 a 261 veces frente a 190 reales), baja la precisión de `0.839` a `0.728` y dispara las sugerencias imposibles hasta 54.
- **La trampa del leakage** muestra `93.4%` de exactitud y `0.948` de precisión porque duplicó 4,000 drones antes del split: el árbol terminó evaluándose sobre copias idénticas de filas que ya había memorizado en entrenamiento.
