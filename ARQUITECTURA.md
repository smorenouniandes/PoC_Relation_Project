# Arquitectura técnica — Matching Mentor–Mentee con PLN

**ISIS 4221 · Procesamiento de Lenguaje Natural · Proyecto PRO 10**
Santiago Moreno Rodríguez · David Esteven Galvis Arévalo · Andrés Felipe Peña Castro

Este documento describe la arquitectura técnica del proyecto, el flujo del
proceso, qué hace cada etapa y cómo se ejecuta. El entregable es el notebook
`proyecto_matching_mentores.ipynb`.

---

## 1. Qué resuelve el proyecto

Emparejar **mentees** (personas en desarrollo profesional) con **mentores**
dentro del programa New Generation, a partir de una descripción textual de cada
persona. En lugar del emparejamiento manual y subjetivo, se construye un
mecanismo sistemático, explicable y reproducible basado en PLN.

El problema se descompone en dos subproblemas de distinta naturaleza:

| Subproblema                     | Entrada → Salida                       | Técnica                          | ¿Tiene verdad de referencia? |
| ------------------------------- | --------------------------------------- | --------------------------------- | ----------------------------- |
| **Extracción de perfil** | texto libre → JSON de 8 campos         | *Fine-tuning* con LoRA/QLoRA    | Sí (el `label`)            |
| **Matching**              | 2 perfiles → puntaje de compatibilidad | Jerarquía + similitud semántica | No (sin pares validados)      |

La distinción es importante: la extracción se evalúa cuantitativamente; el
matching se evalúa de forma cualitativa porque no existe un conjunto de pares
mentor–mentee validados como "buenos".

---

## 2. Arquitectura técnica

### 2.1 Vista de componentes

```
┌──────────────────────────────────────────────────────────────────────┐
│                     proyecto_matching_mentores.ipynb                   │
│                                                                        │
│  ┌────────────┐   ┌──────────────┐   ┌───────────────┐   ┌─────────┐  │
│  │  DATOS     │──▶│  EXTRACCIÓN  │──▶│ REPRESENTACIÓN│──▶│ MATCHING│  │
│  │ (JSONL)    │   │ LoRA/QLoRA   │   │ TF-IDF + emb. │   │ híbrido │  │
│  └────────────┘   └──────────────┘   └───────────────┘   └────┬────┘  │
│                                                               │       │
│                                                        ┌──────▼─────┐ │
│                                                        │ EVALUACIÓN │ │
│                                                        └────────────┘ │
└──────────────────────────────────────────────────────────────────────┘
```

### 2.2 Stack tecnológico

| Capa                    | Herramienta                                                                 | Rol                                      |
| ----------------------- | --------------------------------------------------------------------------- | ---------------------------------------- |
| Modelo base             | **Qwen2.5-0.5B-Instruct** (decoder-only, ~0.5 B parám.)              | Generación texto → JSON                |
| *Fine-tuning*         | **PEFT (LoRA)** + **bitsandbytes (QLoRA/NF4)**                  | Adaptación eficiente del modelo base    |
| Framework ML            | **PyTorch** + **Transformers**                                  | Entrenamiento e inferencia               |
| Embeddings              | **sentence-transformers** (`paraphrase-multilingual-MiniLM-L12-v2`) | Representación semántica (sin ajustar) |
| Representación léxica | **scikit-learn** (TfidfVectorizer, cosine_similarity)                 | Línea base TF-IDF                       |
| Datos / análisis       | **pandas, numpy, matplotlib**                                         | Carga, EDA, visualización               |
| Entorno                 | **Google Colab (GPU T4)**                                             | Ejecución                               |

### 2.3 Decisiones de diseño

- **Modelo pequeño (0.5 B):** suficiente para extracción estructurada y
  entrenable en una GPU gratuita (Colab T4). QLoRA reduce aún más la huella.
- **LoRA solo en la extracción:** es el único subproblema con supervisión real
  (`text`→`label`). El matching no se entrena porque no hay pares etiquetados;
  usar embeddings preentrenados evita el sobreajuste a una regla inventada.
- **Representación desde el `label` estructurado**, no desde el texto libre:
  pone a mentees y mentores en igualdad de condiciones y evita que el texto
  sintético de los mentores contamine la comparación.
- **Matching híbrido con la jerarquía mandando (ALPHA=0.7):** la coincidencia
  de campos es verificable y específica del dominio; la semántica solo afina el
  orden y rompe empates.

---

## 3. Los datos

Dos poblaciones anonimizadas (los clientes reales se reemplazaron por
equivalentes sintéticos, según `data/Equivalencias.txt`):

| Archivo                               | Registros   | `text`             | `label` | Uso                                     |
| ------------------------------------- | ----------- | -------------------- | --------- | --------------------------------------- |
| `data/train_json.jsonl`             | 153 mentees | real                 | sí       | Entrenar/evaluar extracción + matching |
| `data/mentors_with_text_json.jsonl` | 20 mentores | **sintético** | sí       | Aplicar extracción + matching          |

**Esquema del perfil (8 campos):**
`nombre, profesion, cliente, nube, tecnologias, ciudad, hobby, mascotas`.
Los campos `tecnologias`, `nube` y `hobby` son **multivalor** (separados por coma).

**Texto sintético de mentores:** los mentores originales solo tenían `label`
(sin descripción libre). Para cerrar el pipeline texto→perfil se generó un
`text` en lenguaje natural con `data/gen_mentor_text.py`, imitando el estilo de
los mentees y conteniendo todos los campos (validado: 100% recuperables). El
resultado es `data/mentors_with_text_json.jsonl`.

**Jerarquía de campos** (de `Equivalencias.txt`, usada en el matching):
`tecnologias > nube > hobby > cliente > mascotas > profesion > ciudad`.

---

## 4. Flujo del proceso (etapa por etapa)

### Etapa 0 — Preparación del entorno

Instala dependencias, fija `SEED=42`, detecta GPU/CPU y define el modo `QUICK`
(reduce épocas para pruebas rápidas).

### Etapa 1 — Datos y análisis descriptivo

**Qué hace:** carga los dos JSONL y los deja listos para el resto del notebook.

- **Normalización del `label`:** unifica inconsistencias de escritura
  (`Bogota`/`Bogotá`, `Bankamerica`/`Bankamerica Colombia`,
  `Ingeniería de sistemas`/`Ingeniería de Sistemas`). Reduce clientes 12→10,
  ciudades 34→32, profesiones 27→17.
- **Análisis descriptivo:** completitud de campos, distribución de valores,
  longitud de textos.
- **Partición train/dev/test (118/15/20)** sobre los mentees. El `test`
  prioriza perfiles con `cliente`/`ciudad` poco frecuentes para medir
  **generalización** y no memorización.

**Entrada:** JSONL · **Salida:** `mentees`, `mentores`, `train/dev/test_rows`.

### Etapa 2 — Extracción de perfiles con LoRA (núcleo de PLN)

**Qué hace:** adapta el modelo base para convertir texto libre → JSON de 8 campos.

- **Prompt de chat:** mensaje `system` con la tarea y reglas, `user` con el
  texto, `assistant` con el JSON objetivo (claves en orden fijo, `null` para
  ausentes).
- **Máscara de pérdida:** solo los tokens de la respuesta generan gradiente
  (los del prompt se marcan con `-100`). El modelo aprende a *generar* el JSON,
  no a repetir la instrucción.
- **Métricas:** JSON válido, accuracy por campo (multivalor como conjunto),
  exact match, NLL/perplejidad.
- **Comparación:** modelo sin adaptar (baseline) → **LoRA** → **QLoRA** (bono,
  base en NF4 de 4 bits con doble cuantización).
- **Aplicación:** el mejor modelo extrae el perfil de todos los mentees y
  mentores, cerrando el pipeline.

**Entrada:** `train/dev/test_rows` · **Salida:** modelo LoRA + tabla de métricas.

### Etapa 3 — Representación de los perfiles

**Qué hace:** convierte cada perfil en vectores comparables.

- **Serialización:** el `label` se vuelve un texto uniforme centrado en los
  campos del matching.
- **TF-IDF** (unigramas+bigramas) como línea base léxica.
- **Embeddings** multilingües preentrenados (sin ajustar) para afinidad
  semántica (`Python` ≈ `programación`).
- Ambas representaciones viven en un **espacio común** entre mentees y mentores.

**Entrada:** perfiles · **Salida:** `tfidf_*`, `emb_mentees`, `emb_mentores`.

### Etapa 4 — Cálculo del matching

**Qué hace:** calcula compatibilidad mentee→mentor y genera el ranking.

- **Señal estructurada:** coincidencias campo a campo ponderadas por la
  jerarquía, normalizadas a [0,1]. El mentee solo "exige" los campos que aporta.
- **Señal semántica:** similitud coseno de embeddings, reescalada a [0,1].
- **Puntaje híbrido:** `score = ALPHA·jerarquía + (1-ALPHA)·semántica`
  (ALPHA=0.7). Rompe los empates del top-1 que tenía el cruce puramente
  estructurado.
- **Explicación:** texto legible a partir de los campos coincidentes (sin
  inventar).

**Entrada:** representaciones + labels · **Salida:** ranking top-K explicado.

### Etapa 5 — Evaluación

**Qué hace:** mide lo medible y caracteriza lo que no tiene verdad de referencia.

- **Extracción (cuantitativa):** tabla baseline vs LoRA vs QLoRA + accuracy por
  campo + análisis de errores.
- **Matching (cualitativa):** recomendaciones completas para perfiles diversos,
  **sensibilidad a ALPHA** (estabilidad del top-1, empates), **cobertura** y
  **distribución de carga** entre mentores.
- **Limitaciones** declaradas explícitamente (sin ground-truth de matching,
  texto de mentores sintético, tamaño reducido, pesos fijados a priori).

### Etapa 6 — Conclusiones

Síntesis de resultados y trabajo futuro (juicios humanos para habilitar
Precision@K/MRR, taxonomía ESCO, pesos aprendidos).

---

## 5. Diagrama de flujo de datos

```
 texto libre (mentee/mentor)
          │
          ▼
 [Etapa 2] Modelo Qwen + LoRA  ──────────▶  JSON de perfil {8 campos}
          │                                         │
          │                                         ▼
          │                              [Etapa 3] Serializar perfil
          │                                         │
          │                          ┌──────────────┴──────────────┐
          │                          ▼                             ▼
          │                     TF-IDF (léxico)            Embeddings (semántico)
          │                          │                             │
          │                          └──────────────┬──────────────┘
          ▼                                         ▼
 label de referencia              [Etapa 4] score = 0.7·jerarquía + 0.3·semántica
   (evaluación)                                     │
          │                                         ▼
          ▼                                  Ranking top-K + explicación
 [Etapa 5] métricas de extracción     [Etapa 5] evaluación cualitativa del matching
```

---

## 6. Justificación de las decisiones

Los valores no son arbitrarios. Resumen del racional de cada uno:

| Decisión           | Valor                                                                                 | Por qué                                                                                                                                                                                                                                    |
| ------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Modelo base         | Qwen2.5-0.5B-Instruct                                                                 | Multilingüe (buen español), *instruction-tuned* (sigue el formato pedido) y pequeño: entrena en una T4 gratuita. Mismo modelo usado en los laboratorios del curso.                                                                     |
| Técnica de ajuste  | LoRA (`r=8`, `α=16`, `dropout=0.05`)                                           | Configuración estándar de LoRA para tareas de extracción; entrena <1% de los parámetros. `α=2·r` es la relación habitual recomendada.                                                                                              |
| Proyecciones LoRA   | todas (`q,k,v,o,gate,up,down`)                                                      | Adaptar atención y MLP da más capacidad de ajuste que solo atención, a bajo costo de memoria con un modelo de 0.5 B.                                                                                                                     |
| Épocas             | 3 (1 en `QUICK`)                                                                    | Con 118 ejemplos de train, más épocas tienden a sobreajustar; se elige la mejor por NLL de validación.                                                                                                                                   |
| `LR`              | 2e-4                                                                                  | Tasa típica para LoRA; valores mayores desestabilizan los adaptadores.                                                                                                                                                                     |
| `MAX_LENGTH`      | 384 tokens                                                                            | Cubre el perfil más largo (texto + JSON) sin desperdiciar memoria.                                                                                                                                                                         |
| Embeddings          | `paraphrase-multilingual-MiniLM-L12-v2`                                             | Compacto, multilingüe, pensado para similitud semántica de frases. Sin ajustar (no hay datos para ajustarlo).                                                                                                                             |
| Pesos de jerarquía | tec 5 · nube 4 · hobby 3 · cliente 2.5 · mascotas 2 · profesión 1.5 · ciudad 1 | Orden tomado de `Equivalencias.txt`. La afinidad **técnica** (tecnologías, nube) es lo más relevante para una mentoría profesional; los campos personales desempatan. **Pendiente:** validar/ajustar con juicios humanos. |
| `ALPHA`           | 0.7                                                                                   | La jerarquía manda porque es verificable y específica del dominio; la semántica (0.3) afina el orden y rompe empates. Su efecto se explora en la Sección 5.3 del notebook.                                                              |

> Varios de estos valores (pesos, ALPHA, épocas) son **puntos de partida
> razonables**, no óptimos probados. Sin un *ground-truth* de matching no es
> posible optimizarlos contra una métrica; el análisis de sensibilidad (§5.3 del
> notebook) caracteriza su efecto en lugar de "optimizarlos".

---

## 7. Fundamento en la literatura

Las decisiones de diseño se apoyan en la revisión de literatura del documento
PRO 10:

| Artículo                                                                     | Aporte al proyecto                                                                                                                      |
| ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| **Ajjam & Al-Raweshidy (2026)** — *semantic similarity job matching* | Respalda la línea base **TF-IDF + similitud de coseno** y el salto a similitud semántica (Etapa 3–4).                          |
| **Sim & Chung (2026)** — *skill extraction con LLM*                  | Fundamenta usar un **LLM para extraer/estructurar** información de texto ruidoso en español con jerga técnica (Etapa 2).       |
| **Balog et al. (2006)** — *expert finding*                           | Encuadra el matching como **búsqueda de expertos**: la necesidad del mentee es la *query*, el mentor el documento a recuperar. |
| **Liu et al. (2005)** — *finding experts en Q&A*                     | Representar el perfil a partir de su **texto/interacciones**, no solo taxonomías (Etapa 3).                                      |
| **Li et al. (2011)** — *question routing con categoría*             | Justifica **segmentar por campos/categorías** antes de la similitud: base de la señal por jerarquía (Etapa 4).                 |
| **Kumar et al. (2026)** — *NLP + XAI en placement*                   | Motiva la **explicabilidad** de cada recomendación (Etapa 4.5).                                                                  |
| **Ifti et al. (2026)** — *dataset de tutoring*                       | Encuadra el **mentoring/scaffolding** y el *fine-tuning* de modelos para acompañamiento.                                       |

---

## 8. Resultados

Resultados de una ejecución completa en Colab (GPU T4). Con 20 ejemplos de
prueba, las métricas deben leerse como **tendencia**, no como valores exactos.

### 8.1 Extracción de perfiles (conjunto de prueba, 20 mentees)

| Método | JSON válido | Exact match | NLL | Perplejidad | Seg. entrenamiento |
|---|---|---|---|---|---|
| Sin adaptar | 0.00 | 0.00 | 0.611 | 1.84 | 0.0 |
| **LoRA** | **1.00** | **0.35** | **0.104** | **1.11** | 159.7 |
| QLoRA (bono) | 1.00 | 0.25 | 0.137 | 1.15 | 200.5 |

El modelo base producía **0% de JSON válido** (ni siquiera el formato). LoRA
alcanza **100% de formato válido** y **35% de extracción perfecta**, entrenando
solo el **0.88%** de los parámetros (4.4 M de 498 M). QLoRA logra un ajuste
cercano con la base cuantizada en NF4 (**988 MB → 741 MB**).

**Accuracy por campo (LoRA):**

| Campo | nombre | nube | ciudad | mascotas | profesión | tecnologías | hobby | cliente |
|---|---|---|---|---|---|---|---|---|
| Accuracy | 1.00 | 1.00 | 1.00 | 0.95 | 0.90 | 0.80 | 0.70 | 0.60 |

El campo más difícil es **`cliente`** (0.60). El análisis de errores muestra que
casi todos los fallos son el modelo "inventando" un cliente cuando la referencia
es `null` (p. ej. predice una ciudad o un nombre genérico como cliente). Es
decir, el exact match (0.35) está limitado sobre todo por no emitir `null` de
forma fiable, no por extraer mal los campos presentes. Mejora directa: añadir
más ejemplos de entrenamiento con campos nulos.

### 8.2 Matching

| Métrica | Valor |
|---|---|
| Empates en top-1, solo jerarquía | 57 |
| Empates en top-1, híbrido | 0 |
| Cobertura (mentees con recomendación) | 100% |
| Mentores distintos usados como top-1 | 19 / 20 |

La señal semántica justifica su presencia: elimina los 57 empates del cruce
puramente estructurado. El análisis de sensibilidad (notebook §5.3) muestra que,
al pasar de solo-jerarquía a híbrido, entre 30 y 36 de las 153 asignaciones de
top-1 cambian según ALPHA.

### 8.3 Lectura de los resultados

- **LoRA funciona y el salto es claro:** de 0% a 35% de exact match y de 0% a
  100% de JSON válido, con un costo de entrenamiento de ~160 s en T4.
- **QLoRA por debajo de LoRA aquí (0.25 vs 0.35):** la diferencia es de 2
  perfiles sobre 20; con un test tan pequeño es ruido de muestra, no una
  conclusión de que QLoRA sea peor. En calidad de formato y en varios campos
  son equivalentes.
- **El matching cumple su objetivo:** ranking explicable, cobertura total y
  empates resueltos por la señal semántica.

### 8.4 (plantilla para futuras corridas)

| Método | JSON válido | Exact match | NLL | Perplejidad | Seg. entrenamiento |
|---|---|---|---|---|---|
| Sin adaptar | _por llenar_ | _por llenar_ | _por llenar_ | _por llenar_ | 0.0 |
| LoRA | _por llenar_ | _por llenar_ | _por llenar_ | _por llenar_ | _por llenar_ |
| QLoRA (bono) | _por llenar_ | _por llenar_ | _por llenar_ | _por llenar_ | _por llenar_ |

Métricas de matching a reportar: empates en top-1 (solo jerarquía vs híbrido),
cobertura y nº de mentores distintos usados como top-1.

---

## 9. Ejecución

Resumen (detalle en `COMO_EJECUTAR.md`):

1. Subir `proyecto_matching_mentores.ipynb` a **Google Colab**.
2. Activar **GPU T4** (Entorno de ejecución → Cambiar tipo).
3. **Ejecutar todo.** La primera celda de datos pide subir
   `train_json.jsonl` y `mentors_with_text_json.jsonl` (carpeta `data/`).
4. Guardar el notebook **ejecutado** con las salidas visibles (requisito de la
   rúbrica).

**Modo rápido:** definir `QUICK=1` reduce las épocas para validar el flujo.
**Sin GPU:** corren datos, representación y matching; se omite QLoRA y LoRA sería
muy lento.

---

## 10. Estructura del repositorio

```
.
├── proyecto_matching_mentores_ejecutado.ipynb  # ENTREGABLE (con resultados)
├── proyecto_matching_mentores.ipynb            # versión limpia (sin salidas)
├── README.md                          # portada e índice
├── ARQUITECTURA.md                    # este documento
├── COMO_EJECUTAR.md                   # instrucciones de Colab
├── requirements.txt                   # dependencias
└── data/
    ├── train_json.jsonl               # 153 mentees (text + label)
    ├── mentors_json.jsonl             # 20 mentores (solo label) — entrada del generador
    ├── mentors_with_text_json.jsonl   # 20 mentores (text sintético + label)
    ├── Equivalencias.txt              # anonimización + jerarquía + reglas
    └── gen_mentor_text.py             # genera mentors_with_text_json.jsonl
```

> Los dos notebooks tienen el mismo código. El `_ejecutado` incluye todas las
> salidas visibles (es lo que se entrega y se revisa); el otro está limpio para
> volver a ejecutarlo desde cero en Colab.

---

## 11. Limitaciones y consideraciones éticas

### Limitaciones técnicas

- **Sin *ground-truth* de matching.** No hay pares mentor–mentee validados como
  "buenos", por lo que el matching no se evalúa con Precision@K/MRR. El puntaje
  es una regla propia, no una relación observada.
- **Texto de mentores sintético.** La extracción sobre mentores es más fácil que
  sobre mentees (texto regular que siempre menciona todos los campos). El reto
  real de extracción está en los mentees.
- **Escala pequeña.** 153 mentees y 20 mentores; el conjunto de prueba (20
  ejemplos) da métricas con varianza alta. Leer como tendencia, no como valor
  exacto.
- **Pesos fijados a priori**, no aprendidos de datos.

### Consideraciones éticas

- **Datos de personas.** Aunque anonimizados (clientes reales reemplazados por
  sintéticos, países removidos según `Equivalencias.txt`), son perfiles basados
  en personas reales; su uso se limita al contexto académico.
- **Riesgo de sesgo.** Emparejar por campos personales (`hobby`, `mascotas`,
  `ciudad`) puede introducir afinidades irrelevantes o sesgos. Por eso pesan
  menos que los campos técnicos, pero conviene revisarlo con criterio humano.
- **Humano al centro.** El sistema **sugiere y explica**; la decisión final de
  emparejamiento debe quedar en manos de quien administra el programa, no
  automatizarse.
- **Explicabilidad.** Cada recomendación muestra los campos que la sustentan, sin
  texto inventado, para que una persona pueda auditarla.

---

## 12. Reproducibilidad

- **Semilla fija** `SEED=42` controla: selección de la partición, barajado del
  entrenamiento e inicialización. Resultados repetibles entre corridas.
- **Revisión del modelo fijada** (`REVISION=...`) para que Hugging Face descargue
  siempre la misma versión de Qwen2.5-0.5B.
- **Tiempo estimado:** unos minutos de entrenamiento en GPU T4 (LoRA + QLoRA).
- **Dependencias en Colab:** Colab trae `torchao` preinstalado en una versión que
  puede chocar con `peft`. Si aparece un `ImportError` de torchao, ejecutar
  `%pip uninstall -y torchao` antes de instalar el resto (igual que en el
  laboratorio de LoRA/QLoRA del curso) y **reiniciar la sesión**.
- **Advertencia:** Colab actualiza paquetes con el tiempo; fijar versiones
  incompatibles entre `transformers` y `sentence-transformers` provoca
  `ResolutionImpossible`. Si ocurre, instalar sin fijar versiones y dejar que
  pip resuelva un conjunto compatible.

---

## 13. Validación del dato sintético de mentores

El `text` de los mentores se generó con `data/gen_mentor_text.py` a partir de su
`label`, con plantillas variadas (SEED fija) que imitan el estilo narrativo de
los mentees. Se validó que **el 100% de los valores del `label` es recuperable
del texto generado** (cada tecnología, cliente, ciudad, etc. aparece en la
descripción). Esto garantiza que el par `text`→`label` sea un ejemplo de
extracción válido y no un objetivo imposible.

---

## 14. Glosario

| Término                                 | Significado                                                                                                                       |
| ---------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| **LoRA** (*Low-Rank Adaptation*) | Ajuste fino que congela el modelo base y entrena matrices de bajo rango añadidas; entrena <1% de los parámetros.                |
| **QLoRA**                          | LoRA sobre una base cuantizada en 4 bits (**NF4**) con doble cuantización; reduce la memoria de almacenamiento del modelo. |
| **NF4** (*NormalFloat 4-bit*)    | Formato de 4 bits con niveles concentrados cerca de cero, pensado para pesos con distribución normal.                            |
| **Embedding**                      | Vector que representa un texto; textos semánticamente cercanos tienen vectores cercanos.                                         |
| **TF-IDF**                         | Representación léxica que pondera términos por su frecuencia relativa; línea base clásica de recuperación.                  |
| **Similitud de coseno**            | Medida de cercanía entre dos vectores (1 = idénticos en dirección). Con vectores normalizados equivale al producto punto.      |
| **Exact match**                    | La extracción es correcta solo si los 8 campos coinciden con el `label`.                                                       |
| **NLL / Perplejidad**              | Pérdida por token de la respuesta / su exponencial; menor es mejor.                                                              |
| **Decoder-only**                   | Arquitectura de LLM que genera texto token a token (como Qwen, GPT).                                                              |
| **Mentee / Mentor**                | Persona que recibe / ofrece acompañamiento en el programa.                                                                       |
