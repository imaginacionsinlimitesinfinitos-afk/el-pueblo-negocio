# El Pueblo · negocio

La parte pública del negocio de El Pueblo: la página de venta y la fábrica de contenido.

> El producto de pago (el Kit del Alcalde), el plan y los correos **no están aquí**:
> este repositorio es público. `.gitignore` bloquea `kit/` y `privado/` por si acaso.

## Qué hay

| Carpeta | Qué es | Cómo se usa |
|---|---|---|
| `web/` | La página de venta, aviso legal y privacidad | Se publica sola en GitHub Pages al cambiar algo en `web/` |
| `fabrica/` | Guiones de la serie y la fábrica de vídeos | Ver abajo |
| `metricas.csv` | Seguimiento semanal | Rellenar cada lunes |

## Fabricar los vídeos (sin instalar nada)

1. Pestaña **Actions** → **Fabricar vídeos** → **Run workflow**.
2. Escribe la pieza (`01`) o `todas`, y elige la voz.
3. Al terminar (2–5 minutos), abre la ejecución y descarga el archivo **videos-…**.
   Dentro, por cada pieza: `video.mp4` (vertical), `carrusel_XX.png` y `descripcion.txt`.
4. Revisa el vídeo y prográmalo en Instagram, TikTok y YouTube.

La fábrica **produce, no publica**: publicar siempre pasa por tu visto bueno.

También funciona en el móvil, con Termux:

    pkg install python ffmpeg && pip install pillow edge-tts
    python fabrica/fabrica.py --pieza 01

## Editar un guion

Cambia el texto en `fabrica/guiones.json` y vuelve a fabricar. Campos: `gancho`, `hechos`,
`ley`, `cta`. Una pieza con `"estado": "bloqueada"` no se fabrica nunca.

## Pendientes antes de lanzar

- [ ] Activar GitHub Pages: Settings → Pages → Source: **GitHub Actions**
- [ ] En `web/index.html`: enlace de compra de Lemon Squeezy (`#ENLACE_LEMON_SQUEEZY`)
- [ ] En `web/index.html`: acción del formulario de Kit (`#ACCION_FORMULARIO_KIT`)
- [ ] En `web/aviso-legal.html` y `web/privacidad.html`: tus datos (los huecos marcados)
