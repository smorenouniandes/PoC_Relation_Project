# Matching Mentor–Mentee con PLN

**ISIS 4221 · Procesamiento de Lenguaje Natural · Proyecto PRO 10**
Santiago Moreno Rodríguez · David Esteven Galvis Arévalo · Andrés Felipe Peña Castro

Mecanismo de emparejamiento entre **mentores** y **mentees** del programa
New Generation a partir de descripciones textuales de cada persona. Reemplaza el
emparejamiento manual por un proceso sistemático, explicable y reproducible
basado en procesamiento de lenguaje natural.

## Entregable

El proyecto es un notebook ejecutable en Google Colab. Hay dos versiones:

| Notebook | Rol |
|---|---|
| **`proyecto_matching_mentores_ejecutado.ipynb`** | Versión **con los resultados** (todas las salidas visibles). Es la entrega. |
| `proyecto_matching_mentores.ipynb` | Versión **limpia** (sin salidas), para volver a ejecutar desde cero. |

## Idea en una línea

```
texto libre → [LoRA] JSON de perfil → [embeddings + jerarquía] ranking de mentores explicado
```

El PLN interviene en dos puntos:
1. **Extracción de perfiles** (texto → JSON de 8 campos) con *fine-tuning*
   **LoRA/QLoRA** sobre Qwen2.5-0.5B.
2. **Representación semántica** con *embeddings* preentrenados, para el matching.

## Documentación

| Documento | Contenido |
|---|---|
| [`ARQUITECTURA.md`](./ARQUITECTURA.md) | Arquitectura técnica, stack, flujo del proceso, qué hace cada etapa, diagramas |
| [`COMO_EJECUTAR.md`](./COMO_EJECUTAR.md) | Pasos para ejecutar el notebook en Colab |

## Ejecución rápida

1. Sube `proyecto_matching_mentores.ipynb` a [Colab](https://colab.research.google.com/).
2. Activa **GPU T4**.
3. Ejecuta la **celda de instalación** (sección 0) y, cuando Colab lo pida,
   **reinicia la sesión**.
4. **Ejecutar todo** y sube los archivos `data/train_json.jsonl` y
   `data/mentors_with_text_json.jsonl` cuando se soliciten.

> El paso de **reiniciar la sesión** tras instalar es el error más común si se
> omite. Guía detallada en [`COMO_EJECUTAR.md`](./COMO_EJECUTAR.md).

## Estructura

```
proyecto_matching_mentores_ejecutado.ipynb   ← entregable (con resultados)
proyecto_matching_mentores.ipynb             ← versión limpia (sin salidas)
ARQUITECTURA.md · COMO_EJECUTAR.md · README.md ← documentación
requirements.txt                             ← dependencias
data/
├── train_json.jsonl                ← 153 mentees (text + label)
├── mentors_json.jsonl              ← 20 mentores (solo label)
├── mentors_with_text_json.jsonl    ← 20 mentores (text sintético + label)
├── Equivalencias.txt               ← anonimización + jerarquía + reglas
└── gen_mentor_text.py              ← genera mentors_with_text_json.jsonl
```
