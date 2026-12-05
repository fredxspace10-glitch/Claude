---
name: estilos-video
description: Aplica estilos virales de TikTok/Reels/Shorts a cualquier video con ffmpeg - subtitulos animados palabra a palabra (hormozi, mrbeast, karaoke, caja, neon, comic, minimal, clasico...), looks de color (cine, vintage, vhs, glitch, noir, sueno...), movimiento de camara (punch zoom, zoom lento, temblor, pulso), formato vertical 9:16 con fondo desenfocado, titulo gancho, credito, barra de progreso, velocidad y espejo. Usar siempre que el usuario quiera editar un video, ponerle subtitulos o captions, darle un estilo, hacerlo vertical, prepararlo para TikTok/Reels/Shorts, o diga cosas como "ponle subtitulos estilo...", "edita este video", "hazlo viral", "estilo MrBeast/Hormozi", "efecto VHS", "zoom", "look cinematografico". Funciona en Windows, macOS y Linux.
---

# Estilos de video virales

Todo se hace con un solo script: `scripts/estilos.py` (Python 3.8+ y ffmpeg). Ejecutalo con la ruta
del script relativa a esta skill, p. ej. `python "<carpeta de esta skill>/scripts/estilos.py" ...`.
En Windows usa `python`; en macOS/Linux `python3`.

## Flujo de trabajo

1. **Comprueba requisitos** (solo la primera vez): `ffmpeg -version`. Si falta:
   Windows `winget install -e --id Gyan.FFmpeg`, macOS `brew install ffmpeg`, Linux `sudo apt install ffmpeg`.
   Para subtitulos automaticos hace falta `pip install faster-whisper`.
2. **Si el usuario no sabe que estilo quiere**, ensenale el catalogo (`--lista`) o genera muestras de
   todos los subtitulos sobre su propio video para que elija viendolos:
   `python estilos.py VIDEO --muestras --duracion 8` -> carpeta `VIDEO_muestras/` con un mp4 por estilo.
3. **Renderiza** con lo elegido. Si el usuario describe un estilo con palabras ("letras amarillas
   grandes", "como los videos de finanzas"), elige la combinacion mas parecida de la tabla de abajo.
4. Dile al usuario donde quedo el archivo (por defecto `<video>_<estilo>.mp4` junto al original).

La transcripcion se guarda junto al video (`<video>.palabras_<modelo>_<idioma>.json`), asi que probar
varios estilos sobre el mismo video solo transcribe una vez.

## Catalogo

**Subtitulos (`--subs`)**

| estilo | como se ve | ideal para |
|---|---|---|
| `hormozi` | MAYUSCULAS gruesas, borde negro, palabra activa amarilla con pop | podcasts, entrevistas, negocios |
| `mrbeast` | una palabra cada vez, enorme, colores rotando, rebote e inclinacion | retos, entretenimiento |
| `karaoke` | frase completa que se rellena de color al hablar | musica, letras, retro |
| `caja` | palabra activa dentro de una caja morada (estilo CapCut/Submagic) | tutoriales, educativo |
| `clasico` | blanco sobre franja negra semitransparente | cualquier cosa, maxima legibilidad |
| `minimal` | minusculas limpias, sombra suave, fundido | vlogs esteticos, lifestyle |
| `neon` | blanco con resplandor cian, palabra activa rosa | gaming, noche, musica electronica |
| `comic` | amarillo con borde morado, inclinado | humor, memes |
| `aparece` | las palabras aparecen una a una hasta completar la frase | storytelling |
| `verde` | palabra activa verde lima | finanzas, motivacion |
| `rojo` | palabra activa roja grande | true crime, misterio, noticias |
| `centro` | una palabra gigante en el centro | frases impactantes, citas |
| `ninguno` | sin subtitulos | |

**Looks de color (`--look`)**: `vivo`, `cine` (teal & orange + bandas), `vintage`, `byn`, `noir`, `vhs`,
`glitch`, `calido`, `frio`, `sueno` (dreamy glow), `drama`, `ninguno`.

**Movimiento (`--movimiento`)**: `punch` (golpe de zoom cada `--cada` s, por defecto 3), `zoom_lento`,
`temblor`, `pulso`, `ninguno`.

**Formato (`--formato`)**: `vertical` (9:16 con fondo desenfocado, por defecto), `vertical_recorte`
(llena la pantalla recortando), `cuadrado`, `horizontal`, `original`.

**Presets (`--preset-estilo`)**: combinaciones listas.
`podcast`, `youtuber`, `misterio`, `estetico`, `gaming`, `retro`, `motivacion`, `meme`, `cine`.
Cualquier opcion explicita (`--subs`, `--look`, `--movimiento`) sobrescribe la del preset.

## Extras

- `--titulo "NO TE LO VAS A CREER"` rotulo gancho los primeros 3 s
- `--credito "Contenido: @usuario"` credito visible en la esquina todo el video
- `--barra` barra de progreso (color con `--color-barra 0xFF0050`)
- `--velocidad 1.1` acelerar (0.5-2.0, el audio mantiene el tono)
- `--espejo` voltear horizontalmente
- `--fuente "Montserrat Black"` cualquier fuente instalada; `--posicion 0.5` subtitulos al centro
  (0.1 = abajo); `--palabras-linea 2`
- `--inicio 30 --duracion 65` recortar un fragmento
- `--palabras subs.srt` usar subtitulos propios (.srt, .vtt o .json `[{start,end,word}]`) en vez de Whisper
- `--modelo large-v3` mas precision (lento sin GPU NVIDIA); `--idioma auto` / `en` / `pt`...
- `--no-fundido`, `--no-normalizar` (por defecto: fundido y audio a -14 LUFS, el estandar de TikTok)
- `demo` como video genera uno de prueba para ver estilos sin tener un video

## Ejemplos

```bash
python estilos.py clip.mp4 --preset-estilo podcast --titulo "EL SECRETO" --credito "@micanal"
python estilos.py clip.mp4 --subs mrbeast --look vivo --movimiento punch --cada 2.5 --barra
python estilos.py clip.mp4 --subs minimal --look cine --movimiento zoom_lento --formato horizontal
python estilos.py clip.mp4 --subs karaoke --look vhs --palabras letra.srt
python estilos.py clip.mp4 --muestras            # comparar todos los subtitulos
```

Para muchos videos, recorre la carpeta con un bucle (PowerShell:
`Get-ChildItem *.mp4 | % { python estilos.py $_.FullName --preset-estilo podcast }`).

## Problemas frecuentes

- **"No se encontro ffmpeg"**: instalalo (ver paso 1) y abre una terminal nueva.
- **La fuente no se parece**: `Impact` y `Arial Black` vienen en Windows/macOS; en Linux se sustituyen.
  Usa `--fuente` con una fuente instalada.
- **Subtitulos desfasados o con errores**: usa `--modelo medium` o pasa un `.srt` corregido con `--palabras`.
- **Fallo de ffmpeg**: repite con `--depurar` para conservar `graph.txt` y `subs.ass` y revisarlos.
