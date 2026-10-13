"""Exporta un video de marketing/tiktok/*.html a MP4 para TikTok (1080×1920, 30 fps, H.264 + AAC).

La animación es una función pura del tiempo (window.renderAt), así que en vez
de grabar la pantalla se pinta cada cuadro exacto y se captura: no hay saltos
ni desfases aunque la máquina vaya lenta. Los efectos salen del mismo HTML
(window.renderAudio, Web Audio offline); la canción, si se pasa, se mezcla
debajo con un fundido al final.

Requisitos (sin brew):
    python3 -m pip install --user playwright imageio-ffmpeg
    python3 -m playwright install chromium

Uso:
    python3 marketing/tiktok/exportar.py                          # video 1, completo
    python3 marketing/tiktok/exportar.py --hasta 3                # prueba rápida de 3 s
    python3 marketing/tiktok/exportar.py asi-se-juega-aqui.html --bpm 128 \\
        --musica ~/Music/cancion.mp3 --musica-desde 12.4           # video 2 con la canción
"""
import argparse
import base64
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "salida"
FPS = 30
W, H = 1080, 1920


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html", nargs="?", default="mandalo-al-grupo.html", help="video a exportar (en marketing/tiktok)")
    ap.add_argument("--hasta", type=float, default=None, help="segundos a exportar (prueba)")
    ap.add_argument("--bpm", type=float, default=None, help="tempo de la canción (videos escritos en pulsos)")
    ap.add_argument("--musica", default=None, help="archivo de audio de la canción")
    ap.add_argument("--musica-desde", type=float, default=0.0, help="segundo de la canción donde arranca el video")
    ap.add_argument("--vol-musica", type=float, default=1.0)
    ap.add_argument("--vol-efectos", type=float, default=None, help="por defecto 1, o 0.7 si hay canción")
    ap.add_argument("--sin-efectos", action="store_true", help="solo la canción (o mudo si no hay)")
    ap.add_argument("--salida", default=None)
    args = ap.parse_args()

    html = (AQUI / args.html) if not Path(args.html).is_absolute() else Path(args.html)
    out = Path(args.salida) if args.salida else SALIDA / f"2mino-{html.stem}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    musica = Path(args.musica).expanduser() if args.musica else None
    if musica and not musica.exists():
        sys.exit(f"No encuentro la canción: {musica}")
    vol_efectos = args.vol_efectos if args.vol_efectos is not None else (0.7 if musica else 1.0)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    query = "?export=1" + (f"&bpm={args.bpm:g}" if args.bpm else "")

    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        page.goto(html.as_uri() + query)
        page.wait_for_function("window.__ready === true")

        duracion = page.evaluate("window.DURATION")
        if args.hasta:
            duracion = min(duracion, args.hasta)
        total = round(duracion * FPS)

        # Efectos: pista exacta renderizada por el propio HTML
        wav = Path(tmp) / "efectos.wav"
        b64 = page.evaluate("""async () => {
            const blob = await window.renderAudio();
            return await new Promise(r => {
                const fr = new FileReader();
                fr.onload = () => r(fr.result.split(',')[1]);
                fr.readAsDataURL(blob);
            });
        }""")
        wav.write_bytes(base64.b64decode(b64))

        cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-"]
        pistas = []
        if not args.sin_efectos:
            cmd += ["-i", str(wav)]
            pistas.append(f"[{len(pistas) + 1}:a]volume={vol_efectos}[e]")
        if musica:
            cmd += ["-ss", f"{args.musica_desde:.3f}", "-i", str(musica)]
            fin = max(0.0, duracion - 1.5)
            pistas.append(
                f"[{len(pistas) + 1}:a]atrim=0:{duracion:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:d=0.05,afade=t=out:st={fin:.3f}:d=1.5,volume={args.vol_musica}[m]"
            )
        if pistas:
            etiquetas = "".join(f"[{x[-2]}]" for x in pistas)
            mezcla = ";".join(pistas) + f";{etiquetas}amix=inputs={len(pistas)}:normalize=0,alimiter=limit=0.95[a]"
            cmd += ["-filter_complex", mezcla, "-map", "0:v", "-map", "[a]",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        else:
            cmd += ["-map", "0:v"]
        cmd += [
            "-c:v", "libx264", "-preset", "slow", "-crf", "17",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(FPS),
            "-t", f"{duracion:.3f}", "-movflags", "+faststart", str(out),
        ]
        enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

        t0 = time.time()
        for i in range(total):
            page.evaluate(f"window.renderAt({i / FPS})")
            enc.stdin.write(page.screenshot(type="png", clip={"x": 0, "y": 0, "width": W, "height": H}))
            if i % FPS == 0 or i == total - 1:
                hecho = (i + 1) / total
                eta = (time.time() - t0) / hecho * (1 - hecho)
                print(f"\r  cuadro {i + 1}/{total}  ({hecho:4.0%})  quedan ~{eta:3.0f} s", end="", flush=True)
        print()

        enc.stdin.close()
        if enc.wait() != 0:
            sys.exit("ffmpeg falló")
        browser.close()

    if errores:
        print("Errores en la página:", *errores, sep="\n  ")
    print(f"Listo: {out}  ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
