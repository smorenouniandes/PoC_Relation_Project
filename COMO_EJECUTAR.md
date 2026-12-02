# Cómo ejecutar el notebook en Google Colab

Entregable: `proyecto_matching_mentores.ipynb`
Matching Mentor–Mentee con PLN · ISIS 4221 · Proyecto PRO 10

## Pasos

1. Abre [Google Colab](https://colab.research.google.com/) y sube
   `proyecto_matching_mentores.ipynb` (**Archivo → Subir notebook**).

2. Activa GPU: **Entorno de ejecución → Cambiar tipo de entorno → T4 GPU**.
   La GPU es necesaria para el entrenamiento LoRA y el bono QLoRA.

3. Ejecuta las celdas en orden (**Entorno de ejecución → Ejecutar todo**).
   La primera celda de datos abrirá un diálogo para subir **dos archivos**:
   - `train_json.jsonl` (153 mentees)
   - `mentors_with_text_json.jsonl` (20 mentores)

   Ambos están en la carpeta `data/` de este repositorio.

4. Espera a que termine. En T4 el entrenamiento completo toma unos minutos.

## Notas

- **Prueba rápida:** en la celda de setup, cambia `QUICK = ...` por
  `QUICK = True` (o define la variable de entorno `QUICK=1`) para reducir el
  número de épocas y validar el flujo antes de la corrida final.
- **Sin GPU:** el notebook corre el análisis de datos, la representación y el
  matching, pero se salta el entrenamiento QLoRA (requiere `bitsandbytes` en
  CUDA) y el entrenamiento LoRA sería muy lento. Usa GPU para la entrega.
- **Entrega:** guarda el notebook **ya ejecutado**, con todas las salidas
  visibles (es lo que pide la rúbrica).

## Qué contiene el notebook

0. Preparación del entorno
1. Datos y análisis descriptivo (carga, normalización, partición train/dev/test)
2. Extracción de perfiles con **LoRA** y bono **QLoRA** (texto → JSON)
3. Representación de perfiles (TF-IDF + embeddings preentrenados)
4. Cálculo del matching (jerarquía ponderada + similitud semántica)
5. Evaluación (extracción cuantitativa; matching cualitativo + sensibilidad)
6. Conclusiones

## Reproducir el texto sintético de mentores (opcional)

`mentors_with_text_json.jsonl` ya está generado. Para regenerarlo desde
`mentors_json.jsonl`:

```bash
cd data && python3 gen_mentor_text.py
```
