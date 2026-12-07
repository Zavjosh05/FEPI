"""Convierte la grabación del video de PEG a MP4 (H.264) con capítulos y escribe el borrador del índice (indice.md).

Entrada (de test_zz_video_programa_PEG.py, en /video/salida): video_crudo.webm y marcas.json
([segundo, título, responsable, unidad, segundo planeado]). Salida: Video_programa_PEG.mp4, capitulos.txt, marcas_video.json e
indice.md en la misma carpeta.

Las marcas son de tiempo real y la grabación de Playwright se desfasa unos segundos a lo largo del video. Para que cada capítulo
empiece en su tarjeta, se buscan en la grabación las tarjetas de historia (barra verde alta y recuadro blanco con borde verde) y
se emparejan, en orden, con las marcas «HU-…»; las demás marcas se llevan con el desfase de la tarjeta anterior.

Se corre con la imagen de pruebas, que no trae imageio-ffmpeg (se instala en el contenedor desechable), desde sistema/:
    docker compose --profile pruebas run --rm -v <carpeta>:/video pruebas \n        sh -c "pip install -q imageio-ffmpeg && python /documentacion/videos_programas/PEG/grabacion/montar.py"
"""
import json
import pathlib
import subprocess

import imageio_ffmpeg

D = pathlib.Path("/video/salida")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SALIDA = D / "Video_programa_PEG.mp4"


def duracion_de(video):
    """Duración en segundos (ffmpeg la informa en stderr)."""
    info = subprocess.run([FFMPEG, "-i", str(video)], capture_output=True, text=True).stderr
    h, m, s = info.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


marcas = [list(x) for x in json.loads((D / "marcas.json").read_text(encoding="utf-8"))]
# El video empieza con unos segundos en blanco mientras arranca la página: se recorta hasta la primera marca.
corte = max(0.0, marcas[0][0] - 0.5)
for x in marcas:
    x[0] = x[0] - corte
crudo = D / "video_crudo.mkv"
subprocess.run([FFMPEG, "-y", "-ss", f"{corte:.2f}", "-i", str(D / "video_crudo.webm"), "-c:v", "libx264", "-preset", "ultrafast",
                "-crf", "12", "-r", "25", "-an", str(crudo)], check=True, capture_output=True)
duracion = duracion_de(crudo)
print("Grabación:", round(duracion), "s")


def tarjetas_de_historia(video, fps=4, ancho=1280, alto=720):
    """Segundos del video en que aparece cada tarjeta de historia."""
    p = subprocess.Popen([FFMPEG, "-i", str(video), "-vf", f"fps={fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def px(b, x, y):
        i = (y * ancho + x) * 3
        return b[i], b[i + 1], b[i + 2]

    def verde(c):
        return abs(c[0] - 30) < 25 and abs(c[1] - 77) < 25 and abs(c[2] - 43) < 25

    n, previo, inicios = 0, False, []
    while True:
        b = p.stdout.read(ancho * alto * 3)
        if len(b) < ancho * alto * 3:
            break
        es = (verde(px(b, 1250, 60)) and verde(px(b, 49, 125))
              and all(min(px(b, x, 125)) > 245 for x in range(120, 1200, 40)))
        if es and not previo:
            inicios.append(n / fps)
        previo, n = es, n + 1
    return inicios


de_historia = [i for i, x in enumerate(marcas) if x[1].startswith("HU-")]
inicios = tarjetas_de_historia(crudo)
desfase, por_indice, j = 0.0, {}, 0
for i in de_historia:
    for k in range(j, len(inicios)):
        if abs(inicios[k] - (marcas[i][0] + desfase)) <= 25:
            por_indice[i], desfase, j = inicios[k], inicios[k] - marcas[i][0], k + 1
            break
desfase = 0.0
for i, x in enumerate(marcas):
    if i in por_indice:
        desfase = por_indice[i] - x[0]
    x[0] = int(round(por_indice.get(i, x[0] + desfase)))
print("Capítulos alineados con", len(por_indice), "de", len(de_historia), "tarjetas de historia")
(D / "marcas_video.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")

meta = [";FFMETADATA1", "title=PROBOSQUE · Programa Estatal de Guardabosques (PEG) · trámite completo"]
for i, (inicio, titulo, *_resto) in enumerate(marcas):
    fin = marcas[i + 1][0] if i + 1 < len(marcas) else int(duracion)
    meta += ["[CHAPTER]", "TIMEBASE=1/1", f"START={inicio}", f"END={max(fin, inicio + 1)}", f"title={titulo}"]
(D / "capitulos.txt").write_text("\n".join(meta) + "\n", encoding="utf-8")

subprocess.run([FFMPEG, "-y", "-i", str(crudo), "-i", str(D / "capitulos.txt"), "-map_metadata", "1", "-map_chapters", "1",
                "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "25",
                "-movflags", "+faststart", "-an", str(SALIDA)], check=True, capture_output=True)
crudo.unlink()

lineas = ["# Índice del video", "", f"Duración: {int(duracion // 60)} min {int(duracion % 60)} s", "",
          "| Minuto | Parte | Unidad que la opera | Responsable |", "| --- | --- | --- | --- |"]
for inicio, titulo, quien, unidad, *_ in marcas:
    lineas.append(f"| {inicio // 60:02d}:{inicio % 60:02d} | {titulo} | {unidad} | {quien} |")
(D / "indice.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
print(SALIDA, round(SALIDA.stat().st_size / 1e6, 1), "MB", round(duracion), "s")
