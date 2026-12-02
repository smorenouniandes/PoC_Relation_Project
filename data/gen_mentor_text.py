"""Genera `text` sintético para los mentores imitando el estilo de los mentees.

Entrada:  mentors_json.jsonl   (solo tienen label)
Salida:   mentors_with_text_json.jsonl   (text + label, mismo esquema que mentees)

El texto se redacta en lenguaje natural español y menciona TODOS los campos del
label (profesion, cliente, nube, tecnologias, hobby, mascotas, ciudad) para que
el par (text -> label) sea un ejemplo supervisado válido de extracción.
Reproducible con SEED fija.
"""
from __future__ import annotations
import json, random
from pathlib import Path

SEED = 42
rng = random.Random(SEED)

AQUI = Path(__file__).parent
ENTRADA = AQUI / "mentors_json.jsonl"
SALIDA = AQUI / "mentors_with_text_json.jsonl"


def _lista_natural(valor: str) -> str:
    """'Python, SQL, Looker' -> 'Python, SQL y Looker'."""
    items = [x.strip() for x in str(valor).split(",") if x.strip()]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " y " + items[-1]


# Plantillas de apertura (profesión + cliente). Varias para dar variedad.
INTRO = [
    "{nombre}. Es profesional en {profesion} y acompaña como mentor a la cuenta {cliente}.",
    "{nombre}. Con formación en {profesion}, es mentor dentro del equipo de {cliente}.",
    "{nombre}. Profesional de {profesion}, participa como mentor en la cuenta {cliente}.",
    "{nombre}. Es {profesion} y actualmente mentorea en el equipo de {cliente}.",
]
NUBE = [
    "Tiene experiencia en la nube {nube}.",
    "Ha trabajado principalmente con la nube {nube}.",
    "Su experiencia en nube se centra en {nube}.",
]
TEC = [
    "Maneja tecnologías como {tec}.",
    "Entre sus herramientas técnicas están {tec}.",
    "Domina {tec}.",
]
HOBBY = [
    "En su tiempo libre disfruta de {hobby}.",
    "Fuera del trabajo le gusta dedicarse a {hobby}.",
    "Como pasatiempos prefiere {hobby}.",
]
MASCOTA = [
    "Tiene {mascotas} en casa.",
    "Le gustan los animales, en especial {mascotas}.",
    "Comparte su hogar con {mascotas}.",
]
CIUDAD = [
    "Vive en {ciudad}.",
    "Actualmente reside en {ciudad}.",
    "Está ubicado en {ciudad}.",
]


def _frase(plantillas, **kw) -> str:
    return rng.choice(plantillas).format(**kw)


def construir_text(label: dict) -> str:
    partes = [_frase(INTRO,
                     nombre=label["nombre"],
                     profesion=label.get("profesion") or "su área",
                     cliente=label.get("cliente") or "su cuenta")]
    if label.get("nube"):
        partes.append(_frase(NUBE, nube=_lista_natural(label["nube"])))
    if label.get("tecnologias"):
        partes.append(_frase(TEC, tec=_lista_natural(label["tecnologias"])))
    if label.get("hobby"):
        partes.append(_frase(HOBBY, hobby=_lista_natural(label["hobby"])))
    if label.get("mascotas"):
        partes.append(_frase(MASCOTA, mascotas=label["mascotas"]))
    if label.get("ciudad"):
        partes.append(_frase(CIUDAD, ciudad=label["ciudad"]))
    return " ".join(partes)


def main():
    mentores = [json.loads(l) for l in ENTRADA.open(encoding="utf-8") if l.strip()]
    with SALIDA.open("w", encoding="utf-8") as f:
        for m in mentores:
            registro = {"text": construir_text(m["label"]), "label": m["label"]}
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    print(f"Generados {len(mentores)} mentores con text -> {SALIDA.name}")


if __name__ == "__main__":
    main()
