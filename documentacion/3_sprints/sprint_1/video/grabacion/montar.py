"""Convierte la grabación a MP4 (H.264) con capítulos por historia y escribe el índice del video."""
import json
import pathlib
import subprocess

import imageio_ffmpeg

D = pathlib.Path("/video/salida")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
crudo = D / "video_crudo.webm"
marcas = json.loads((D / "marcas.json").read_text(encoding="utf-8"))

# Duración de la grabación (ffmpeg la informa en stderr).
info = subprocess.run([FFMPEG, "-i", str(crudo)], capture_output=True, text=True).stderr
h, m, s = [x for x in info.split("Duration: ")[1].split(",")[0].split(":")]
duracion = int(h) * 3600 + int(m) * 60 + float(s)

# Playwright graba algo menos de lo que transcurre: las marcas (tiempo real) se escalan a la duración del video.
# La última parte («Lo que sigue») dura 10 s.
fin_real = marcas[-1][0] + 10
if fin_real > duracion:
    factor = duracion / fin_real
    marcas = [(int(round(s * factor)), titulo) for s, titulo in marcas]

meta = [";FFMETADATA1", "title=PROBOSQUE · Sprint 1 · Historias de usuario en la plataforma"]
for i, (inicio, titulo) in enumerate(marcas):
    fin = marcas[i + 1][0] if i + 1 < len(marcas) else int(duracion)
    meta += ["[CHAPTER]", "TIMEBASE=1/1", f"START={inicio}", f"END={max(fin, inicio + 1)}", f"title={titulo}"]
(D / "capitulos.txt").write_text("\n".join(meta) + "\n", encoding="utf-8")

salida = D / "Video_sprint_1_historias_de_usuario.mp4"
subprocess.run([FFMPEG, "-y", "-i", str(crudo), "-i", str(D / "capitulos.txt"), "-map_metadata", "1", "-map_chapters", "1",
                "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "25",
                "-movflags", "+faststart", "-an", str(salida)], check=True, capture_output=True)

lineas = ["# Índice del video", "", f"Duración: {int(duracion // 60)} min {int(duracion % 60)} s", ""]
for inicio, titulo in marcas:
    lineas.append(f"- {inicio // 60:02d}:{inicio % 60:02d} · {titulo}")
(D / "indice.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
print(salida, round(salida.stat().st_size / 1e6, 1), "MB", round(duracion), "s")
