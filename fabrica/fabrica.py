#!/usr/bin/env python3
"""LA FÁBRICA — de guion a vídeo vertical y carrusel, sin tocar nada a mano.

Lee fabrica/guiones.json y, por cada pieza, produce en salida/pieza_NN/:
  video.mp4        vertical 1080x1920 (Reels, TikTok, Shorts), con voz si hay motor
  carrusel_XX.png  láminas 1080x1350 para Instagram
  descripcion.txt  texto listo para pegar al publicar

Uso:
  python3 fabrica/fabrica.py --pieza 01              # una pieza
  python3 fabrica/fabrica.py --todas                 # todas las no bloqueadas
  python3 fabrica/fabrica.py --pieza 01 --voz ninguna   # sin voz (texto en pantalla)

Requisitos: Python 3.10+, Pillow, ffmpeg. Voz opcional: `pip install edge-tts`
(gratuito, sin llave). En Termux: pkg install python ffmpeg && pip install pillow edge-tts

Leyes de la fábrica:
- Una pieza "bloqueada" no se fabrica nunca.
- Todo vídeo lleva el aviso de narración generada con IA (Ley 8 de la Carta).
- La fábrica produce; no publica. Publicar exige el visto bueno del alcalde.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
RAIZ = BASE.parent
GUIONES = BASE / "guiones.json"
SALIDA = RAIZ / "salida"

PAPEL = (246, 241, 231)
TINTA = (31, 27, 22)
SUAVE = (107, 98, 88)
SELLO = (156, 59, 34)
VOZ_DEFECTO = "es-ES-AlvaroNeural"

FUENTES_SERIF = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/system/fonts/NotoSerif-Bold.ttf",          # Android / Termux
    "/system/fonts/Roboto-Bold.ttf",
]
FUENTES_SANS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/system/fonts/Roboto-Regular.ttf",
]


def fuente(candidatas: list[str], tam: int) -> ImageFont.FreeTypeFont:
    for ruta in candidatas:
        if Path(ruta).exists():
            return ImageFont.truetype(ruta, tam)
    return ImageFont.load_default(size=tam)


def frases(texto: str) -> list[str]:
    """Parte un texto en frases, uniendo las muy cortas con la siguiente."""
    partes = [p.strip() for p in re.split(r"(?<=[.!?])\s+", texto) if p.strip()]
    out: list[str] = []
    for p in partes:
        if out and len(out[-1]) < 45:
            out[-1] = f"{out[-1]} {p}"
        else:
            out.append(p)
    return out


def segmentos(p: dict) -> list[tuple[str, str]]:
    """(etiqueta, texto) en orden de aparición."""
    segs = [("CICATRIZ " + p["pieza"], p["gancho"])]
    segs += [("LOS HECHOS", f) for f in frases(p["hechos"])]
    segs += [("LA LEY", f) for f in frases(p["ley"])]
    segs.append(("EL PUEBLO", p["cta"]))
    return segs


def lamina(etiqueta: str, texto: str, ancho: int, alto: int, aviso: str,
           pie: str) -> Image.Image:
    img = Image.new("RGB", (ancho, alto), PAPEL)
    d = ImageDraw.Draw(img)
    margen = int(ancho * 0.09)
    f_etq = fuente(FUENTES_SANS, int(ancho * 0.032))
    f_pie = fuente(FUENTES_SANS, int(ancho * 0.026))
    # Texto principal: el mayor tamaño que quepa en el 62 % del alto.
    for tam in range(int(ancho * 0.085), int(ancho * 0.04), -2):
        f_txt = fuente(FUENTES_SERIF, tam)
        cols = max(10, int((ancho - 2 * margen) / (tam * 0.52)))
        lineas = textwrap.wrap(texto, cols)
        alto_txt = len(lineas) * int(tam * 1.28)
        if alto_txt <= alto * 0.62:
            break
    y = (alto - alto_txt) // 2
    d.text((margen, y - int(ancho * 0.11)), etiqueta, font=f_etq, fill=SELLO)
    d.line((margen, y - int(ancho * 0.06), margen + int(ancho * 0.12),
            y - int(ancho * 0.06)), fill=SELLO, width=6)
    for linea in lineas:
        d.text((margen, y), linea, font=f_txt, fill=TINTA)
        y += int(tam * 1.28)
    d.text((margen, alto - int(alto * 0.075)), pie, font=f_pie, fill=SUAVE)
    d.text((margen, alto - int(alto * 0.045)), aviso, font=f_pie, fill=SUAVE)
    return img


def ejecutar(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Falló: {' '.join(cmd[:3])}…\n{r.stderr[-800:]}")


def duracion(ruta: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", str(ruta)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def voz(texto: str, destino: Path, motor: str, nombre_voz: str) -> bool:
    """Genera la locución. Devuelve False si no hay motor disponible."""
    if motor != "edge":
        return False
    exe = shutil.which("edge-tts")
    if not exe:
        print("  · edge-tts no instalado: el vídeo saldrá sin voz", file=sys.stderr)
        return False
    try:
        ejecutar([exe, "--voice", nombre_voz, "--text", texto,
                  "--write-media", str(destino)])
        return destino.exists() and destino.stat().st_size > 0
    except RuntimeError as exc:
        print(f"  · la voz falló ({str(exc)[:120]}): sin voz", file=sys.stderr)
        return False


def fabricar(p: dict, aviso: str, motor: str, nombre_voz: str) -> Path:
    carpeta = SALIDA / f"pieza_{p['pieza']}"
    carpeta.mkdir(parents=True, exist_ok=True)
    segs = segmentos(p)
    pie = f"El Pueblo · {p['titulo']}"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clips: list[Path] = []
        for i, (etq, txt) in enumerate(segs):
            vertical = lamina(etq, txt, 1080, 1920, aviso, pie)
            png = tmp / f"s{i:02d}.png"
            vertical.save(png)
            lamina(etq, txt, 1080, 1350, aviso, pie).save(
                carpeta / f"carrusel_{i + 1:02d}.png")
            mp3 = tmp / f"s{i:02d}.mp3"
            clip = tmp / f"s{i:02d}.mp4"
            if voz(txt, mp3, motor, nombre_voz):
                dur = duracion(mp3) + 0.35
                audio = ["-i", str(mp3)]
            else:
                dur = max(2.6, len(txt.split()) / 2.6)
                audio = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
            ejecutar(["ffmpeg", "-y", "-loop", "1", "-i", str(png), *audio,
                      "-t", f"{dur:.2f}", "-r", "30", "-c:v", "libx264",
                      "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100",
                      "-ac", "2", "-shortest", str(clip)])
            clips.append(clip)
        lista = tmp / "lista.txt"
        lista.write_text("".join(f"file '{c}'\n" for c in clips))
        video = carpeta / "video.mp4"
        ejecutar(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                  "-c", "copy", "-movflags", "+faststart", str(video)])
    (carpeta / "descripcion.txt").write_text(descripcion(p, aviso), encoding="utf-8")
    return carpeta


def descripcion(p: dict, aviso: str) -> str:
    return (f"{p['gancho']}\n\n"
            f"Cicatriz n.º {p['pieza']} de El Pueblo: un proyecto real construido "
            f"con agentes de IA desde un móvil.\n\n"
            f"📌 La plantilla gratis y el método completo: enlace en el perfil.\n\n"
            f"{aviso}.\n\n"
            "#inteligenciaartificial #chatgpt #claude #gemini #productividad #ia "
            "#emprendimiento\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="La fábrica de El Pueblo")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--pieza", help="número de pieza, p. ej. 01")
    g.add_argument("--todas", action="store_true")
    ap.add_argument("--voz", choices=["edge", "ninguna"], default="edge")
    ap.add_argument("--nombre-voz", default=VOZ_DEFECTO)
    a = ap.parse_args()

    datos = json.loads(GUIONES.read_text(encoding="utf-8"))
    aviso = datos.get("aviso", "Narración generada con IA")
    piezas = datos["piezas"]
    if a.pieza:
        piezas = [p for p in piezas if p["pieza"] == a.pieza.zfill(2)]
        if not piezas:
            print(f"No existe la pieza {a.pieza}", file=sys.stderr)
            return 1
    hechas = 0
    for p in piezas:
        if p.get("estado") == "bloqueada":
            print(f"✘ pieza {p['pieza']} bloqueada: {p.get('nota', '')}")
            continue
        carpeta = fabricar(p, aviso, a.voz, a.nombre_voz)
        print(f"✔ pieza {p['pieza']} → {carpeta.relative_to(RAIZ)} "
              f"({duracion(carpeta / 'video.mp4'):.0f} s)")
        hechas += 1
    return 0 if hechas else 1


if __name__ == "__main__":
    raise SystemExit(main())
