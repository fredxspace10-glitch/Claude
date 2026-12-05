#!/usr/bin/env python3
"""
estilos.py - Aplica estilos virales a un video: subtitulos animados, looks de color,
movimiento de camara, formato vertical y extras. Funciona en Windows, macOS y Linux.

Requisitos: Python 3.8+ y ffmpeg en el PATH.
Para subtitulos automaticos: pip install faster-whisper

Ejemplos:
  python estilos.py --lista
  python estilos.py video.mp4 --subs hormozi --look vivo --formato vertical
  python estilos.py video.mp4 --subs mrbeast --movimiento punch --barra --titulo "NO TE LO VAS A CREER"
  python estilos.py video.mp4 --subs karaoke --palabras subtitulos.srt
  python estilos.py video.mp4 --muestras          # un clip de prueba por cada estilo de subtitulos
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

# --------------------------------------------------------------------------------------
# Catalogo de estilos
# --------------------------------------------------------------------------------------
# Colores en formato web (#RRGGBB). size = fraccion de la altura del video.
# modo: resalta | una | karaoke | caja | frase | aparece
SUBS = {
    "hormozi": dict(desc="MAYUSCULAS gruesas, borde negro, palabra activa amarilla con 'pop' (estilo podcast viral)",
                    font="Arial Black", size=0.050, color="#FFFFFF", borde="#000000", grosor=0.12,
                    sombra=3, mayus=True, palabras=3, modo="resalta", activos=["#FFE500"], pop=1.15, pos=0.30),
    "mrbeast": dict(desc="Palabra a palabra, ENORME, colores que rotan y rebote al aparecer",
                    font="Impact", size=0.085, color="#FFFFFF", borde="#000000", grosor=0.11,
                    sombra=5, mayus=True, palabras=1, modo="una", activos=["#FFE500", "#3CFF3C", "#FF3B3B", "#3CC8FF"],
                    pop=1.25, pos=0.45, rota=True),
    "karaoke": dict(desc="Frase completa que se rellena de color mientras se habla",
                    font="Arial Black", size=0.042, color="#FFFFFF", borde="#000000", grosor=0.10,
                    sombra=2, mayus=True, palabras=5, modo="karaoke", activos=["#00E5FF"], pos=0.28),
    "caja": dict(desc="Palabra activa dentro de una caja de color (estilo CapCut / Submagic)",
                 font="Arial Black", size=0.046, color="#FFFFFF", borde="#000000", grosor=0.09,
                 sombra=0, mayus=True, palabras=3, modo="caja", activos=["#7B2FF7"], pos=0.30),
    "clasico": dict(desc="Texto blanco sobre franja negra semitransparente (subtitulo TikTok de siempre)",
                    font="Arial", size=0.036, color="#FFFFFF", borde="#000000", grosor=0.0,
                    sombra=0, mayus=False, palabras=6, modo="frase", fondo="#000000", fondo_alpha=0.35, pos=0.22),
    "minimal": dict(desc="Minimalista: minusculas limpias, sombra suave y fundido (vlog / estetico)",
                    font="Arial", size=0.034, color="#FFFFFF", borde="#000000", grosor=0.0,
                    sombra=2, mayus=False, minus=True, palabras=6, modo="frase", pos=0.18, blur=0.6),
    "neon": dict(desc="Neon brillante con resplandor azul/rosa (gaming, noche, musica)",
                 font="Arial Black", size=0.048, color="#FFFFFF", borde="#00E5FF", grosor=0.10,
                 sombra=0, mayus=True, palabras=3, modo="resalta", activos=["#FFE6FA"], borde_activo="#FF2BD6",
                 pop=1.15, pos=0.30, blur=1.6),
    "comic": dict(desc="Amarillo con borde morado, inclinado y con rebote (humor, memes, gaming)",
                  font="Impact", size=0.060, color="#FFE500", borde="#4B0082", grosor=0.14,
                  sombra=4, mayus=True, palabras=2, modo="resalta", activos=["#FFFFFF"], pop=1.2, pos=0.32,
                  angulo=-4),
    "aparece": dict(desc="Las palabras van apareciendo una a una hasta completar la frase",
                    font="Arial Black", size=0.046, color="#FFFFFF", borde="#000000", grosor=0.11,
                    sombra=3, mayus=True, palabras=4, modo="aparece", activos=["#3CFF3C"], pop=1.1, pos=0.30),
    "verde": dict(desc="Blanco con palabra activa verde lima (finanzas, motivacion, emprendimiento)",
                  font="Arial Black", size=0.050, color="#FFFFFF", borde="#000000", grosor=0.12,
                  sombra=3, mayus=True, palabras=2, modo="resalta", activos=["#39FF14"], pop=1.18, pos=0.35),
    "rojo": dict(desc="Palabra activa roja y grande, tono dramatico (true crime, misterio, noticias)",
                 font="Impact", size=0.056, color="#FFFFFF", borde="#000000", grosor=0.12,
                 sombra=4, mayus=True, palabras=3, modo="resalta", activos=["#FF1E1E"], pop=1.22, pos=0.30),
    "centro": dict(desc="Una palabra gigante en el centro de la pantalla, sin distracciones",
                   font="Arial Black", size=0.075, color="#FFFFFF", borde="#000000", grosor=0.12,
                   sombra=4, mayus=True, palabras=1, modo="una", activos=["#FFFFFF"], pop=1.18, pos=0.50),
}

# Looks de color (filtros de ffmpeg que admiten cualquier tamano). "{L}" se sustituye por etiquetas internas.
LOOKS = {
    "ninguno": ("Sin cambios de color", ""),
    "vivo": ("Colores vivos y nitidos (el look que mas retiene)",
             "eq=contrast=1.08:saturation=1.35,unsharp=5:5:0.6"),
    "cine": ("Cinematografico: tonos teal & orange, contraste y bandas negras",
             "curves=r='0/0 0.5/0.52 1/1':g='0/0 0.5/0.5 1/0.97':b='0/0.06 0.5/0.47 1/0.92',"
             "eq=contrast=1.12:saturation=1.08,"
             "drawbox=x=0:y=0:w=iw:h=ih*0.07:color=black:t=fill,drawbox=x=0:y=ih*0.93:w=iw:h=ih*0.07:color=black:t=fill"),
    "vintage": ("Sepia antiguo con vineta y grano",
                "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,vignette=PI/4,noise=alls=12:allf=t"),
    "byn": ("Blanco y negro con contraste fuerte", "hue=s=0,eq=contrast=1.3"),
    "noir": ("Cine negro: B/N muy contrastado y vineta", "hue=s=0,eq=contrast=1.55:brightness=-0.04,vignette=PI/3.5"),
    "vhs": ("Cinta VHS: colores desplazados, ruido y lineas",
            "rgbashift=rh=-5:bh=5,noise=alls=16:allf=t,eq=saturation=1.3,gblur=sigma=0.7,"
            "drawgrid=w=iw:h=4:t=1:color=black@0.22"),
    "glitch": ("Fallos digitales intermitentes cada pocos segundos",
               "rgbashift=rh=16:bh=-16:gv=6:enable='lt(mod(t,1.9),0.12)',"
               "noise=alls=45:allf=t:enable='lt(mod(t,1.9),0.12)',eq=contrast=1.05"),
    "calido": ("Tonos calidos de atardecer", "colorbalance=rs=.08:gs=.02:bs=-.08:rm=.06:bm=-.06,eq=saturation=1.1"),
    "frio": ("Tonos frios y azulados", "colorbalance=rs=-.06:bs=.10:rm=-.04:bm=.08,eq=saturation=1.05"),
    "sueno": ("Dreamy: resplandor suave y brillante",
              "split[{L}a][{L}b];[{L}b]gblur=sigma=18[{L}c];[{L}a][{L}c]blend=all_mode=screen:all_opacity=0.35,"
              "eq=saturation=1.1"),
    "drama": ("Dramatico: contraste alto, poco color y vineta", "eq=contrast=1.25:saturation=0.8,vignette=PI/4"),
}

MOVIMIENTOS = {
    "ninguno": "Camara fija",
    "zoom_lento": "Zoom lento continuo (Ken Burns), da sensacion de tension",
    "punch": "Golpes de zoom cada pocos segundos (ritmo de edicion viral)",
    "temblor": "Camara temblando (accion, sustos, momentos intensos)",
    "pulso": "Zoom que late suave como un corazon",
}

FORMATOS = {
    "vertical": ("9:16 con fondo desenfocado (TikTok, Reels, Shorts)", (1080, 1920)),
    "vertical_recorte": ("9:16 recortando el centro (llena la pantalla)", (1080, 1920)),
    "cuadrado": ("1:1 con fondo desenfocado (feed de Instagram/Facebook)", (1080, 1080)),
    "horizontal": ("16:9 (YouTube)", (1920, 1080)),
    "original": ("Mantiene el tamano original", None),
}


# --------------------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------------------
def need(binary):
    path = shutil.which(binary)
    if not path:
        hint = {"ffmpeg": "Windows: winget install Gyan.FFmpeg | Mac: brew install ffmpeg | Linux: sudo apt install ffmpeg"}
        sys.exit(f"ERROR: no se encontro '{binary}'. {hint.get(binary, '')}")
    return path


def probe(path):
    out = subprocess.run([need("ffprobe"), "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                          "-of", "json", path], capture_output=True, text=True, encoding="utf-8")
    if out.returncode != 0:
        sys.exit(f"ERROR: no se pudo leer el video '{path}'.\n{out.stderr}")
    data = json.loads(out.stdout)
    vs = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))
    w, h = (vs[0]["width"], vs[0]["height"]) if vs else (1080, 1920)
    return float(data["format"].get("duration", 0)), w, h, audio


def ass_color(web, alpha=0.0):
    web = web.lstrip("#")
    r, g, b = web[0:2], web[2:4], web[4:6]
    return f"&H{int(alpha * 255):02X}{b}{g}{r}".upper()


def ass_inline(web):
    web = web.lstrip("#")
    return f"&H{web[4:6]}{web[2:4]}{web[0:2]}&".upper()


def ts(t):
    cs = int(round(max(0.0, t) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def clean(text):
    return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ").strip()


# --------------------------------------------------------------------------------------
# Palabras con tiempos: Whisper, JSON o SRT
# --------------------------------------------------------------------------------------
def transcribe(video, model="small", language="es"):
    cache = os.path.splitext(video)[0] + f".palabras_{model}_{language}.json"
    if os.path.exists(cache):
        print(f"Usando transcripcion guardada: {cache}")
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("ERROR: para subtitulos automaticos instala faster-whisper:  pip install faster-whisper\n"
                 "       (o pasa tus propios subtitulos con --palabras archivo.srt)")
    print(f"Transcribiendo con Whisper '{model}' (la primera vez descarga el modelo)...")
    wm = WhisperModel(model, device="auto", compute_type="default")
    segs, info = wm.transcribe(video, language=None if language in ("", "auto") else language,
                               word_timestamps=True, vad_filter=True)
    words = []
    for seg in segs:
        for w in seg.words or []:
            if w.word.strip():
                words.append({"start": round(w.start, 3), "end": round(w.end, 3), "word": w.word.strip()})
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False)
    print(f"Transcripcion lista: {len(words)} palabras (guardada en {cache}).")
    return words


def load_words(path):
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return [{"start": float(w["start"]), "end": float(w["end"]), "word": str(w.get("word", w.get("text", "")))}
                for w in data]
    # SRT / VTT: reparte el tiempo de cada bloque entre sus palabras segun su longitud
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    tre = r"(\d+):(\d+):(\d+)[,.](\d+)"
    words = []
    for block in re.split(r"\n\s*\n", text):
        m = re.search(tre + r"\s*-->\s*" + tre, block)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        b = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        body = " ".join(block[m.end():].split())
        body = re.sub(r"<[^>]+>", "", body)
        toks = body.split()
        total = sum(len(t) + 1 for t in toks) or 1
        t = a
        for tok in toks:
            d = (b - a) * (len(tok) + 1) / total
            words.append({"start": round(t, 3), "end": round(t + d, 3), "word": tok})
            t += d
    return words


def demo_words(duration):
    frase = ("esto es lo que nadie te cuenta sobre como hacer videos virales en tiktok "
             "y te lo voy a explicar en menos de un minuto mira bien").split()
    words, t = [], 0.3
    while t < duration - 0.3:
        for w in frase:
            if t >= duration - 0.3:
                break
            d = 0.18 + 0.035 * len(w)
            words.append({"start": round(t, 3), "end": round(t + d, 3), "word": w})
            t += d + 0.04
        t += 0.5
    return words


# --------------------------------------------------------------------------------------
# Subtitulos .ass
# --------------------------------------------------------------------------------------
def groups_of(words, n):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= n or w["start"] - cur[-1]["end"] > 0.8):
            out.append(cur)
            cur = []
        cur.append(w)
        if w["word"][-1:] in ".!?":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def build_ass(words, st, W, H, dur, font=None, posicion=None, palabras=None, titulo="", credito="",
              titulo_seg=3.0):
    vertical = H > W
    scale = H if vertical else H * 1.25
    size = max(16, int(scale * st["size"]))
    font = font or st["font"]
    outline = round(size * st["grosor"], 1)
    pos = posicion if posicion is not None else st["pos"]
    if not vertical:
        pos = min(pos, 0.12) if pos < 0.45 else pos
    align = 5 if pos >= 0.45 else 2
    margin_v = 0 if align == 5 else int(H * pos)
    n = palabras or st["palabras"]
    blur = st.get("blur", 0)
    angle = st.get("angulo", 0)
    pop = st.get("pop", 1.0)
    act = st.get("activos", ["#FFE500"])
    border_style = 3 if st.get("fondo") else 1
    back = ass_color(st.get("fondo", "#000000"), st.get("fondo_alpha", 0.5)) if st.get("fondo") else ass_color("#000000", 0.4)
    out_col = ass_color(st.get("fondo", st["borde"]), st.get("fondo_alpha", 0)) if st.get("fondo") else ass_color(st["borde"])
    box_pad = max(6, int(size * 0.22))

    prim, sec = st["color"], act[0]
    if st["modo"] == "karaoke":
        prim, sec = act[0], st["color"]
    head = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
        "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: Sub,{font},{size},{ass_color(prim)},{ass_color(sec)},{out_col},{back},-1,0,0,0,100,100,1,"
        f"{angle},{border_style},{box_pad if border_style == 3 else outline},{st['sombra']},{align},70,70,{margin_v},1",
        f"Style: Box,{font},{size},{ass_color(st['color'], 1)},{ass_color(st['color'], 1)},{ass_color(act[0])},"
        f"&HFF000000,-1,0,0,0,100,100,1,{angle},3,{box_pad},0,{align},70,70,{margin_v},1",
        f"Style: Titulo,{font},{int(size * 0.8)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H20101010,-1,0,0,0,100,100,1,0,3,"
        f"{max(10, int(size * 0.22))},0,8,70,70,{int(H * (0.11 if vertical else 0.06))},1",
        f"Style: Credito,Arial,{int(H * (0.022 if vertical else 0.03))},&H30FFFFFF,&H30FFFFFF,&H60000000,&H00000000,"
        f"-1,0,0,0,100,100,0,0,1,2,1,9,40,40,{int(H * 0.05)},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    ev = []

    def add(layer, a, b, text, style="Sub"):
        a, b = max(0.0, a), min(dur, b)
        if b > a:
            ev.append(f"Dialogue: {layer},{ts(a)},{ts(b)},{style},,0,0,0,,{text}")

    if credito:
        add(3, 0, dur, clean(credito), "Credito")
    if titulo:
        add(4, 0.1, min(titulo_seg, dur), r"{\fad(150,250)}" + clean(titulo.upper()), "Titulo")

    def fmt(w):
        t = clean(w["word"])
        if st.get("mayus"):
            t = t.upper()
        if st.get("minus"):
            t = t.lower()
        return t

    base_tags = r"{\blur%s}" % blur if blur else ""
    border_act = st.get("borde_activo")
    pop_in = (r"\fscx%d\fscy%d\t(0,90,\fscx%d\fscy%d)\t(90,170,\fscx100\fscy100)"
              % (80, 80, int(pop * 100), int(pop * 100))) if pop > 1 else ""

    groups = groups_of([w for w in words if w["start"] < dur], n)
    wi = 0
    for gi, g in enumerate(groups):
        g_end = min(g[-1]["end"] + 0.35, groups[gi + 1][0]["start"] if gi + 1 < len(groups) else dur)
        toks = [fmt(w) for w in g]
        modo = st["modo"]

        if modo == "frase":
            add(0, g[0]["start"], g_end, base_tags + r"{\fad(120,120)}" + " ".join(toks))
            wi += len(g)
            continue

        if modo == "karaoke":
            parts = []
            for i, w in enumerate(g):
                nxt = g[i + 1]["start"] if i + 1 < len(g) else w["end"]
                parts.append(r"{\kf%d}%s" % (max(1, int(round((nxt - w["start"]) * 100))), toks[i]))
            add(0, g[0]["start"], g_end, base_tags + r"{\fad(80,80)}" + " ".join(parts))
            wi += len(g)
            continue

        for i, w in enumerate(g):
            a = w["start"]
            b = g[i + 1]["start"] if i + 1 < len(g) else g_end
            if b <= a:
                b = a + 0.08
            col = ass_inline(act[wi % len(act)])
            wi += 1

            if modo == "una":
                rot = r"\frz%d" % (4 if (wi % 2) else -4) if st.get("rota") else ""
                add(0, a, b, base_tags + r"{\c%s%s%s}" % (col, rot, pop_in) + toks[i])
            elif modo == "resalta":
                hl = r"{\c%s%s\fscx%d\fscy%d}" % (col, (r"\3c" + ass_inline(border_act)) if border_act else "",
                                                 int(pop * 100), int(pop * 100))
                text = " ".join((hl + t + r"{\r}" + base_tags) if j == i else t for j, t in enumerate(toks))
                add(0, a, b, base_tags + text)
            elif modo == "aparece":
                vis = []
                for j, t in enumerate(toks):
                    if j < i:
                        vis.append(t)
                    elif j == i:
                        vis.append(r"{\c%s%s}" % (col, pop_in) + t + r"{\r}" + base_tags)
                    else:
                        vis.append(r"{\alpha&HFF&}" + t + r"{\alpha&H00&}")
                add(0, a, b, base_tags + " ".join(vis))
            elif modo == "caja":
                # capa 0: caja de color solo detras de la palabra activa; capa 1: el texto encima
                box = " ".join((r"{\1a&HFF&\3a&H00&\3c%s}" % col + t + r"{\alpha&HFF&}") if j == i
                               else (r"{\alpha&HFF&}" + t) for j, t in enumerate(toks))
                add(0, a, b, box, "Box")
                add(1, a, b, " ".join(toks))
    return "\n".join(head + ev) + "\n"


# --------------------------------------------------------------------------------------
# Grafo de filtros de ffmpeg
# --------------------------------------------------------------------------------------
def build_graph(args, W, H, dur, ass_name, audio):
    f = []
    src = "[0:v]setpts=PTS-STARTPTS"
    if args.velocidad != 1.0:
        src += f",setpts=PTS/{args.velocidad}"
    if args.espejo:
        src += ",hflip"
    fmt = args.formato
    if fmt in ("vertical", "cuadrado"):
        f.append(f"{src},split=2[bgsrc][fgsrc]")
        f.append(f"[bgsrc]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                 f"gblur=sigma=30,eq=brightness=-0.12[bg]")
        f.append(f"[fgsrc]scale={W}:{H}:force_original_aspect_ratio=decrease[fg]")
        f.append(f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[fmt]")
    elif fmt == "vertical_recorte":
        f.append(f"{src},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[fmt]")
    elif fmt == "horizontal":
        f.append(f"{src},scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1[fmt]")
    else:
        f.append(f"{src},scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1[fmt]")

    chain = "[fmt]fps=30"
    m = args.movimiento
    every = args.cada
    if m == "zoom_lento":
        chain += (f",scale=w='trunc({W}*(1+0.12*t/{max(dur, 1):.3f})/2)*2':h=-2:eval=frame,"
                  f"crop={W}:{H},setsar=1")
    elif m == "punch":
        z = f"(1+0.16*max(0,1-mod(t,{every})/0.35))"
        chain += f",scale=w='trunc({W}*{z}/2)*2':h=-2:eval=frame,crop={W}:{H},setsar=1"
    elif m == "pulso":
        z = "(1.04+0.035*sin(2*PI*t*1.2))"
        chain += f",scale=w='trunc({W}*{z}/2)*2':h=-2:eval=frame,crop={W}:{H},setsar=1"
    elif m == "temblor":
        chain += (f",scale={int(W * 1.08) // 2 * 2}:-2,"
                  f"crop={W}:{H}:x='(iw-ow)/2+{W * 0.012:.1f}*sin(t*37)':y='(ih-oh)/2+{H * 0.010:.1f}*cos(t*29)',setsar=1")
    f.append(chain + "[mov]")

    look = LOOKS[args.look][1]
    if look:
        f.append("[mov]" + look.replace("{L}", "lk") + "[lookout]")
        cur = "lookout"
    else:
        cur = "mov"

    post = f"[{cur}]format=yuv420p"
    if args.fundido:
        post += f",fade=t=in:st=0:d=0.3,fade=t=out:st={max(0, dur - 0.4):.3f}:d=0.4"
    if args.barra:
        bh = max(6, int(H * 0.007))
        post += f",drawbox=x=0:y=ih-{bh}:w='iw*t/{dur:.3f}':h={bh}:color={args.color_barra}@0.95:t=fill"
    if ass_name:
        post += f",ass={ass_name}"
    f.append(post + "[vout]")

    if audio:
        a = "[0:a]asetpts=PTS-STARTPTS"
        if args.velocidad != 1.0:
            a += f",atempo={args.velocidad}"
        if args.fundido:
            a += f",afade=t=in:st=0:d=0.2,afade=t=out:st={max(0, dur - 0.4):.3f}:d=0.4"
        if args.normalizar:
            a += ",loudnorm=I=-14:TP=-1.5:LRA=11"
        f.append(a + ",aresample=48000[aout]")
    return ";\n".join(f)


def render(args, src, out, words, sub_style, inicio=0.0, duracion=0.0):
    total, iw, ih, audio = probe(src)
    if args.formato == "original":
        W, H = iw // 2 * 2, ih // 2 * 2
    else:
        W, H = FORMATOS[args.formato][1]
    dur_in = (duracion or (total - inicio)) if total else duracion
    dur = dur_in / args.velocidad

    tmp = tempfile.mkdtemp(prefix="estilos_")
    ass_name = ""
    try:
        if sub_style != "ninguno" or args.titulo or args.credito:
            ws = []
            if sub_style != "ninguno":
                ws = [dict(w, start=(w["start"] - inicio) / args.velocidad, end=(w["end"] - inicio) / args.velocidad)
                      for w in words if inicio <= w["start"] < inicio + dur_in]
            st = SUBS.get(sub_style, SUBS["hormozi"])
            ass_name = "subs.ass"
            with open(os.path.join(tmp, ass_name), "w", encoding="utf-8") as fh:
                fh.write(build_ass(ws if sub_style != "ninguno" else [], st, W, H, dur, font=args.fuente,
                                   posicion=args.posicion, palabras=args.palabras_linea,
                                   titulo=args.titulo, credito=args.credito))
        graph = build_graph(args, W, H, dur, ass_name, audio)
        with open(os.path.join(tmp, "graph.txt"), "w", encoding="utf-8") as fh:
            fh.write(graph)
        out_abs = os.path.abspath(out)
        os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)
        cmd = [need("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-stats"]
        if inicio:
            cmd += ["-ss", f"{inicio:.3f}"]
        if duracion:
            cmd += ["-t", f"{duracion:.3f}"]
        cmd += ["-i", os.path.abspath(src), "-filter_complex_script", "graph.txt", "-map", "[vout]"]
        if audio:
            cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "-t", f"{dur:.3f}", out_abs]
        # ffmpeg se ejecuta dentro de la carpeta temporal: asi la ruta del .ass no necesita escaparse (Windows)
        r = subprocess.run(cmd, cwd=tmp)
        if r.returncode != 0:
            sys.exit(f"ERROR: ffmpeg fallo. Filtros usados guardados en {os.path.join(tmp, 'graph.txt')}")
    finally:
        if args.depurar:
            print(f"Archivos temporales en: {tmp}")
        elif os.path.isdir(tmp):
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"Listo: {out}")
    return out


# --------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------
def print_catalog():
    print("\nSUBTITULOS (--subs)")
    for k, v in SUBS.items():
        print(f"  {k:<12} {v['desc']}")
    print("  ninguno      Sin subtitulos")
    print("\nLOOKS DE COLOR (--look)")
    for k, (d, _) in LOOKS.items():
        print(f"  {k:<12} {d}")
    print("\nMOVIMIENTO (--movimiento)")
    for k, d in MOVIMIENTOS.items():
        print(f"  {k:<12} {d}")
    print("\nFORMATO (--formato)")
    for k, (d, _) in FORMATOS.items():
        print(f"  {k:<17} {d}")
    print("\nPRESETS (--preset-estilo): combinaciones listas")
    for k, v in PRESETS.items():
        print(f"  {k:<12} {v['desc']}")
    print()


PRESETS = {
    "podcast": dict(desc="Podcast/entrevista: hormozi + vivo + punch + barra", subs="hormozi", look="vivo",
                    movimiento="punch", barra=True),
    "youtuber": dict(desc="Retos/entretenimiento: mrbeast + vivo + punch", subs="mrbeast", look="vivo",
                     movimiento="punch", barra=True),
    "misterio": dict(desc="True crime / misterio: rojo + noir + zoom lento", subs="rojo", look="noir",
                     movimiento="zoom_lento"),
    "estetico": dict(desc="Vlog estetico: minimal + sueno + zoom lento", subs="minimal", look="sueno",
                     movimiento="zoom_lento"),
    "gaming": dict(desc="Gaming: neon + glitch + temblor suave", subs="neon", look="glitch", movimiento="pulso"),
    "retro": dict(desc="Retro: karaoke + vhs", subs="karaoke", look="vhs", movimiento="ninguno"),
    "motivacion": dict(desc="Motivacion/finanzas: verde + drama + zoom lento", subs="verde", look="drama",
                       movimiento="zoom_lento", barra=True),
    "meme": dict(desc="Humor/memes: comic + vivo + temblor", subs="comic", look="vivo", movimiento="temblor"),
    "cine": dict(desc="Cinematografico: minimal + cine + zoom lento", subs="minimal", look="cine",
                 movimiento="zoom_lento"),
}


def main():
    p = argparse.ArgumentParser(description="Aplica estilos virales a un video (subtitulos, color, movimiento, formato).",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("video", nargs="?", help="Video de entrada")
    p.add_argument("-o", "--salida", help="Archivo de salida (por defecto: <video>_<estilo>.mp4)")
    p.add_argument("--lista", action="store_true", help="Muestra todos los estilos disponibles")
    p.add_argument("--preset-estilo", choices=list(PRESETS), help="Combinacion lista de estilos")
    p.add_argument("--subs", default=None, choices=list(SUBS) + ["ninguno"], help="Estilo de subtitulos")
    p.add_argument("--look", default=None, choices=list(LOOKS), help="Look de color")
    p.add_argument("--movimiento", default=None, choices=list(MOVIMIENTOS), help="Movimiento de camara")
    p.add_argument("--formato", default="vertical", choices=list(FORMATOS))
    p.add_argument("--cada", type=float, default=3.0, help="Segundos entre golpes de zoom (punch)")
    p.add_argument("--titulo", default="", help="Rotulo/gancho en los primeros segundos")
    p.add_argument("--credito", default="", help="Credito visible en la esquina, p. ej. 'Contenido: @usuario'")
    p.add_argument("--barra", action=argparse.BooleanOptionalAction, default=None, help="Barra de progreso abajo")
    p.add_argument("--color-barra", default="0xFFE500", help="Color de la barra (0xRRGGBB)")
    p.add_argument("--espejo", action="store_true", help="Voltear la imagen horizontalmente")
    p.add_argument("--velocidad", type=float, default=1.0, help="1.1 = 10%% mas rapido (0.5 a 2.0)")
    p.add_argument("--fundido", action=argparse.BooleanOptionalAction, default=True, help="Fundido al entrar/salir")
    p.add_argument("--normalizar", action=argparse.BooleanOptionalAction, default=True, help="Volumen a -14 LUFS")
    p.add_argument("--fuente", default=None, help="Fuente de los subtitulos (p. ej. 'Montserrat Black')")
    p.add_argument("--posicion", type=float, default=None, help="Altura de los subtitulos: 0.1 abajo ... 0.5 centro")
    p.add_argument("--palabras-linea", type=int, default=None, help="Palabras por bloque de subtitulo")
    p.add_argument("--palabras", help="Subtitulos propios: .srt, .vtt o .json [{start,end,word}]")
    p.add_argument("--modelo", default="small", help="Modelo Whisper: tiny/base/small/medium/large-v3")
    p.add_argument("--idioma", default="es", help="Idioma del audio ('auto' para detectar)")
    p.add_argument("--inicio", type=float, default=0.0, help="Segundo de inicio")
    p.add_argument("--duracion", type=float, default=0.0, help="Duracion en segundos (0 = hasta el final)")
    p.add_argument("--muestras", action="store_true",
                   help="Genera un clip corto por cada estilo de subtitulos para compararlos")
    p.add_argument("--crf", type=int, default=20, help="Calidad (menor = mejor, 18-23)")
    p.add_argument("--preset", default="veryfast", help="Velocidad de codificacion x264")
    p.add_argument("--depurar", action="store_true", help="Conserva los archivos temporales")
    args = p.parse_args()

    if args.lista or not args.video:
        print_catalog()
        if not args.video:
            print("Uso: python estilos.py VIDEO [--subs ESTILO] [--look LOOK] [--movimiento MOV] ...  (--help)")
        return

    pr = PRESETS.get(args.preset_estilo or "", {})
    args.subs = args.subs or pr.get("subs", "hormozi")
    args.look = args.look or pr.get("look", "ninguno")
    args.movimiento = args.movimiento or pr.get("movimiento", "ninguno")
    if args.barra is None:
        args.barra = pr.get("barra", False)
    if not 0.5 <= args.velocidad <= 2.0:
        sys.exit("ERROR: --velocidad debe estar entre 0.5 y 2.0")

    video = args.video
    if video != "demo" and not os.path.exists(video):
        sys.exit(f"ERROR: no existe el archivo '{video}'")
    if video == "demo":  # video de prueba generado, util para ver los estilos sin tener un video
        video = os.path.abspath("demo_estilos.mp4")
        subprocess.run([need("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=12",
                        "-f", "lavfi", "-i", "sine=frequency=220:duration=12", "-shortest",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", video], check=True)
        args.palabras = args.palabras or "demo"

    need_words = args.subs != "ninguno" or args.muestras
    words = []
    if need_words:
        if args.palabras == "demo":
            words = demo_words(probe(video)[0])
        elif args.palabras:
            words = load_words(args.palabras)
        else:
            words = transcribe(video, args.modelo, args.idioma)

    base = os.path.splitext(args.salida or video)[0]
    if args.muestras:
        folder = base + "_muestras"
        os.makedirs(folder, exist_ok=True)
        start = args.inicio or (words[0]["start"] if words else 0.0)
        for name in SUBS:
            render(args, video, os.path.join(folder, f"{name}.mp4"), words, name,
                   inicio=start, duracion=args.duracion or 8.0)
        print(f"\nMuestras listas en: {folder}")
        return

    tag = args.preset_estilo or "_".join(x for x in (args.subs, args.look, args.movimiento) if x not in ("ninguno",))
    out = args.salida or f"{base}_{tag or 'estilo'}.mp4"
    render(args, video, out, words, args.subs, inicio=args.inicio, duracion=args.duracion)


if __name__ == "__main__":
    main()
