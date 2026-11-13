# Guía paso a paso — Semanas 1 a 3 (Fase 2)

Esta guía explica qué hace cada pieza, en qué orden correrla en tu computador y cómo
defender cada resultado en la reunión.

---

## Paso 0 — Preparar el entorno (30 min, una sola vez)

1. **Instala Python 3.13** (no 3.15). Motivo: HyRAM+ 6.1 necesita `scipy<1.15`, y SciPy 1.14
   solo trae instaladores hasta Python 3.13. Con 3.15 el `pip install` fallará o compilará
   SciPy desde cero. Puedes tener 3.13 y 3.15 a la vez (en Windows usa `py -3.13`).
2. **Instala Git** y **VS Code** (con la extensión de Python). Git es obligatorio según el plan
   (Apéndice A): todo el código vive en un repositorio.
3. Descomprime `h2ng-hyram.zip`, abre la carpeta en VS Code y en la terminal:
   ```powershell
   py -3.13 -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   git init
   git add .
   git commit -m "Semanas 1-3: baseline Fase 1, spec v1, primer lote"
   ```
4. Comprueba: `python -c "import hyram; print(hyram.__version__)"` → `6.1`.

> El instalador gráfico de HyRAM+ (GUI) sigue siendo útil para una sola verificación
> (ver D5 en `DECISIONS.md`). La API de Python y la GUI usan el mismo motor de cálculo.

---

## Semana 1 — Reproducir la Fase 1 (verificación)

**Por qué:** antes de generar cientos de escenarios hay que demostrar que el código
produce exactamente lo mismo que la GUI de Laura. Si no, ningún resultado posterior es creíble.
Es el único "hard stop" del plan (M1).

**Qué hace `src/h2ng/phase1_reference.py`:** guarda, como números, los valores que aparecen
en las capturas de los apéndices A, B y C de la tesis de Laura (flujo de calor en 10
receptores, sobrepresión e impulso en 3, masa inflamable, alcance LFL, AIR).
Es la "verdad de referencia".

**Qué hace `scripts/hyram_baseline.py`:** para cada combustible (CH₄, B1, B2, H₂) y estación
(30 °C, −15 °C) llama a tres funciones de la API:

| Función de HyRAM+ | Modelo físico | Qué sacamos |
|---|---|---|
| `analyze_jet_plume` | Pluma sin ignición + tobera nocional Yuceil/Otugen | Caudal másico, distancia al LFL |
| `jet_flame_analysis` | Jet fire (llama de chorro) + radiación | Flujo de calor en receptores, longitud de llama |
| `compute_overpressure("bst", …)` | Ignición retardada, Baker-Strehlow-Tang Mach 0.35 | Sobrepresión, impulso, masa inflamable |

Luego compara cada valor con la GUI y clasifica: **Match** ≤1 %, **Small diff.** 1–5 %,
**Mismatch** >5 %.

**Córrelo:** `python scripts/hyram_baseline.py` → abre `results/phase1/comparison.csv` en Excel.

**Resultado (actualizado 28 oct):** 137 valores; los 137 coinciden dentro del 0.3 %.
El 27 oct había 17 diferencias de 1.4–2.6 % en el receptor de 10 m: venían de usar y = 1.5 m.
La GUI solo acepta números enteros en las posiciones, así que Laura corrió con y = 2 m. Con y = 2 m
la API coincide al 0.05 % (ver D5 en DECISIONS.md).

**Cómo explicarlo si te preguntan:**
- La prueba manual de H₂ verano (28 oct) lo resolvió: la GUI no deja escribir 1.5; con y = 1 da
  5501 Pa, igual que la API con y = 1. Laura usó y = 2 m, y con ese valor todo coincide.
- Hallazgo de transcripción: inicialmente leí 184.3 W/m² a 31 m para H₂ verano; con zoom era
  164.3 — la API lo confirmó. Eso muestra por qué la comparación automática vale la pena.

**`tests/test_phase1_baseline.py`:** con `pytest -q` se re-ejecuta esta comparación cada vez
que cambies algo. Si una prueba falla, rompiste algo.

**Correcciones de la Fase 1 que quedan confirmadas** (sección 8 del plan):
1. Los valores de sobrepresión de H₂ a 10 m están invertidos en el texto (el apéndice C dice
   5.354 kPa verano / 5.046 kPa invierno).
2. "BST a Mach 35" → BST es solo para sobrepresión, a Mach 0.35.
3. Receptores distintos por amenaza → ahora uno solo (x = 5, 10, 20, 30, 50, 100 m; y = 1.5 m).

**QRA (`scripts/qra_check.py`):** en la Fase 1 el QRA fallaba para mezclas porque HyRAM+ busca
las frecuencias de fuga por defecto según el nombre del combustible. Solución: crear el
conjunto de componentes explícitamente con `create_component_set(...)`. Ahora corre para B1 y
B2 (~45 s cada uno). Los AIR obtenidos son **preliminares** (frecuencias por defecto del CH₄,
un solo trabajador): no se comparan aún con los de Laura porque falta su distribución de
ocupantes y semilla aleatoria.

---

## Semana 2 — Especificación de escenarios (hito M1)

**Por qué:** si los rangos están escritos en un archivo con su fuente, cualquier persona
puede regenerar el estudio, y los asesores aprueban rangos, no resultados sueltos.

**`spec/scenarios.yaml`:** cada variable tiene unidad, valor base, niveles, justificación,
fuente y estado (`proposed` → `approved`). Tu tarea antes de la reunión: completar las fuentes
marcadas `[to confirm]` / `(to cite)` (presión CSA Z662, normales climáticas de Environment
Canada).

**Lo que debes pedir en la reunión:** aprobación de rangos (sobre todo presión) y acceso a los
datos experimentales del caso de validación (Guo et al. 2023, metano). El caso de validación
publicado es la "segunda capa" de verificación del plan; queda abierto para la semana 4.

---

## Semana 3 — Herramienta automática (scenarios.py + runner.py)

**`src/h2ng/scenarios.py`:** lee el YAML y construye:
- *One-at-a-time (OAT):* cada variable recorre sus niveles, las demás quedan en el valor base.
- *Factorial:* todas las combinaciones de las variables elegidas (aquí H₂ × diámetro).
Cada escenario recibe un ID único (hash de sus entradas): el mismo escenario siempre tiene el
mismo ID, así se detectan duplicados.

**`src/h2ng/runner.py`:** ejecuta un escenario y devuelve UNA fila con todas las salidas:
caudal, alcance LFL, longitud de llama, flujo de calor en los receptores, **distancias a 1.6 /
4.7 / 25 kW/m²**, sobrepresión, impulso, masa inflamable, estado y tiempo.
- Cada amenaza (pluma, llama, sobrepresión) está aislada: si una falla, las otras se guardan
  (estado `partial`).
- Corre en paralelo (`--workers`).
- Las distancias de daño se obtienen con una sola llamada en una malla de 160 puntos e
  interpolación (25 veces más rápido que buscar por bisección, mismo resultado ±2 cm).

**Córrelo:** `python scripts/run_batch.py --workers 4` y luego `python scripts/make_figures.py`.

**Resultado (27 oct):** 54 escenarios, 4.5 min en 2 núcleos, 50 completos + 4 parciales.

**Cómo interpretar los hallazgos:**
1. **Tendencias opuestas con H₂:** al pasar de 0 a 20 % H₂, el alcance LFL sube 11 % (el LFL
   de la mezcla baja por Le Chatelier y el H₂ es más difusivo), pero la distancia a 4.7 kW/m²
   baja 6 % (la llama de H₂ tiene menor fracción radiante: 0.08 vs 0.16 del CH₄).
2. **Costo computacional:** combustible puro 0.6 s; mezcla 12 s. Las mezclas usan cálculos de
   propiedades de mezcla (CoolProp) mucho más lentos. Esto alimenta directamente SO4 (Monte
   Carlo) y la justificación de modelos sustitutos.
3. **Falla a 50 % H₂:** el solver de la llama (`_flame.py`) da "Singular matrix" con 50 % H₂ y
   fugas ≥5 mm. Pluma y sobrepresión sí funcionan. Pendiente: barrer 40–60 % para ver dónde
   empieza y reportarlo (posible issue para Sandia).
4. **Piso del BST:** la sobrepresión vale 1.01 kPa igual a 50 m y a 100 m. Es un límite de la
   curva BST, no un resultado físico. No reportar "1 kPa a 50 m" como hallazgo.
5. **Receptores dentro de la llama:** el flujo a 10 m para CH₄ (~240 kW/m²) está dentro de la
   llama visible (~12 m). Por eso ahora reportamos distancias a umbrales en lugar de flujos
   puntuales.

---

## Cómo usar Gemini Pro y ChatGPT Plus en este proyecto

- Úsalos para **leer artículos** (p. ej. pedir un resumen de la metodología de Joshi et al. 2025
  o extraer la tabla de frecuencias de fuga) y **revisar redacción** en inglés/francés.
- No les pidas números de HyRAM+: todos los valores deben salir de los scripts (regla 1 del
  README).
- Antes de aceptar código de ellos, córrelo con `pytest -q`.

---

## Lista de verificación antes de la reunión

- [ ] Correr `pytest -q` en tu computador (21 pruebas en verde).
- [ ] Revisar `results/phase1/comparison.csv` y poder explicar las 17 diferencias pequeñas.
- [ ] Completar fuentes `[to confirm]` en `spec/scenarios.yaml`.
- [ ] Ensayar las 5 diapositivas con las notas del orador (≈10 min).
- [ ] Llevar las 4 preguntas de decisión (diapositiva 5).
