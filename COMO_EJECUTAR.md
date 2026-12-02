# Cómo ejecutar el notebook

Matching Mentor–Mentee con PLN · ISIS 4221 · Proyecto PRO 10

Hay dos notebooks con el mismo código:

- **`proyecto_matching_mentores_ejecutado.ipynb`** — ya ejecutado, con todas las
  salidas visibles. Es el que se entrega y se revisa.
- **`proyecto_matching_mentores.ipynb`** — versión limpia, para volver a
  ejecutar desde cero.

Para **reproducir** el ejercicio, usa la versión limpia siguiendo los pasos de
abajo. Para solo **ver los resultados**, abre la versión ejecutada.

---

## Ejecución en Google Colab (recomendado)

### 1. Subir el notebook
Abre [Google Colab](https://colab.research.google.com/) y sube
`proyecto_matching_mentores.ipynb` (**Archivo → Subir notebook**).

### 2. Activar GPU
**Entorno de ejecución → Cambiar tipo de entorno → T4 GPU.**
La GPU es necesaria para el entrenamiento LoRA y el bono QLoRA.

### 3. Instalar dependencias (primera celda, sección 0)
La primera celda de código desinstala `torchao` (la versión de Colab choca con
`peft`) e instala el resto dejando que pip resuelva versiones compatibles.
Ejecútala.

> ⚠️ **Paso crítico:** tras instalar, Colab suele pedir **reiniciar la sesión**
> (sale un botón "Restart session", o ve a *Entorno de ejecución → Reiniciar
> sesión*). **Reinicia** y luego continúa. Si no reinicias, puede aparecer un
> `ImportError` de torchao o conflictos de versiones ya cargadas.

### 4. Ejecutar todo
Después de reiniciar, usa **Entorno de ejecución → Ejecutar todo**.

Una de las primeras celdas (sección 1) abrirá un diálogo para subir **dos
archivos** de la carpeta `data/` de este repositorio:
- `train_json.jsonl` (153 mentees)
- `mentors_with_text_json.jsonl` (20 mentores)

### 5. Esperar y guardar
En T4 el entrenamiento (LoRA + QLoRA) toma unos minutos. Al terminar, guarda el
notebook **con las salidas visibles** (es lo que pide la rúbrica):
**Archivo → Descargar → Descargar .ipynb**.

---

## Orden correcto, en resumen

```
1. Subir notebook  →  2. GPU T4  →  3. Celda de instalación
→  REINICIAR SESIÓN  →  4. Ejecutar todo (subir los 2 JSONL cuando se pida)
→  5. Guardar con salidas
```

El reinicio de sesión entre el paso 3 y el 4 es el error más común si se omite.

---

## Opciones y notas

- **Prueba rápida:** el notebook lee `QUICK` de una variable de entorno. Para
  activarlo, en la celda de setup reemplaza la línea
  `QUICK = os.environ.get("QUICK", "0") == "1"` por `QUICK = True`. Reduce las
  épocas de entrenamiento para validar el flujo rápido antes de la corrida real.
- **Sin GPU:** corren datos, representación y matching, pero el bono QLoRA se
  omite (necesita `bitsandbytes` en CUDA) y LoRA sería muy lento. Usa GPU.
- **Fijar versiones exactas (opcional):** para reproducibilidad estricta, tras
  instalar ejecuta `!pip freeze > requirements.lock.txt` y guarda ese archivo.

---

## Ejecución local (alternativa)

Requiere una GPU NVIDIA para el entrenamiento. Instalar dependencias:

```bash
pip install -r requirements.txt
```

y abrir el notebook con Jupyter. La celda de subida detecta los archivos en
`data/` automáticamente si ejecutas desde la raíz del repositorio.

---

## Qué contiene el notebook

0. Preparación del entorno
1. Datos y análisis descriptivo (carga, normalización, partición train/dev/test)
2. Extracción de perfiles con **LoRA** y bono **QLoRA** (texto → JSON)
3. Representación de perfiles (TF-IDF + embeddings preentrenados)
4. Cálculo del matching (jerarquía ponderada + similitud semántica)
5. Evaluación (extracción cuantitativa; matching cualitativo + sensibilidad)
6. Conclusiones

---

## Reproducir el texto sintético de mentores (opcional)

`mentors_with_text_json.jsonl` ya está generado. Para regenerarlo desde
`mentors_json.jsonl`:

```bash
cd data && python3 gen_mentor_text.py
```
