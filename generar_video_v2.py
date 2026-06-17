#!/usr/bin/env python3
"""
Generador de Shorts/Reels vertical 9:16 con:
- Guion AI (Ollama local o plantillas mejoradas)
- Clips HD de Pexels (video real) o imagenes + Ken Burns
- Voz en español (Edge TTS)
- Subtitulos estilo TikTok (burn-in, letra grande, centrada)
- Musica de fondo opcional
- Transiciones suaves

Requisitos:
    pip install -r requirements.txt
    sudo apt install ffmpeg

Uso:
    python generar_video_v2.py "Los mejores trucos de productividad" --slides 5 --voz colombia --musica
"""

import argparse
import asyncio
import json
import os
import random
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass

import aiohttp
import edge_tts
from PIL import Image, ImageDraw, ImageFont


@dataclass
class Segmento:
    titulo: str
    texto: str
    palabras: List[str]  # Para subtitulos por palabra


class GeneradorShorts:
    """Generador vertical 9:16 optimizado para Shorts/Reels/TikTok."""

    # 9:16 vertical HD
    ANCHO = 1080
    ALTO = 1920

    VOCES = {
        "mujer": "es-ES-ElviraNeural",
        "hombre": "es-ES-AlvaroNeural",
        "mexico": "es-MX-DaliaNeural",
        "argentina": "es-AR-ElenaNeural",
        "colombia": "es-CO-SalomeNeural",
        "peru": "es-PE-CamilaNeural",
        "chile": "es-CL-CatalinaNeural",
        "venezuela": "es-VE-PaolaNeural",
        "uruguay": "es-UY-ValentinaNeural",
    }

    # Plantillas mejoradas por categoria (fallback si no hay Ollama)
    TEMPLATES = {
        "general": [
            "{tema}: lo que nadie te conto y cambiara tu forma de verlo.",
            "El secreto detras de {tema} que pocos conocen.",
            "Si te importa {tema}, esto te va a impactar.",
            "La verdad sobre {tema} que los expertos ocultan.",
            "Como dominar {tema} en menos tiempo del que imaginas.",
            "El error mas comun con {tema} y como evitarlo.",
            "Descubri esto sobre {tema} y no lo puedo creer.",
        ],
        "tecnologia": [
            "Este truco de {tema} ahorra horas de trabajo.",
            "La herramienta de {tema} que uso todos los dias.",
            "Por que {tema} esta revolucionando el mercado.",
            "Tutorial rapido: domina {tema} en 60 segundos.",
            "El futuro de {tema} llego antes de lo previsto.",
        ],
        "negocios": [
            "Como monetizar {tema} desde cero.",
            "La estrategia de {tema} que genera ingresos pasivos.",
            "Error que arruina {tema} y como corregirlo.",
            "Escalar {tema}: el metodo probado.",
        ],
    }

    def __init__(self, output_dir: str = "videos_generados", pexels_key: Optional[str] = None):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir = Path(tempfile.mkdtemp())
        self.cache_dir = Path(".cache_media")
        self.cache_dir.mkdir(exist_ok=True)
        self.pexels_key = pexels_key or os.getenv("PEXELS_API_KEY", "")

    # ------------------------------------------------------------------
    # Guion
    # ------------------------------------------------------------------
    def generar_guion(self, tema: str, num_segmentos: int = 5) -> List[Segmento]:
        """Intenta usar Ollama local; si falla, usa plantillas."""
        guion = self._guion_con_ollama(tema, num_segmentos)
        if guion:
            return guion
        return self._guion_con_plantillas(tema, num_segmentos)

    def _guion_con_ollama(self, tema: str, n: int) -> Optional[List[Segmento]]:
        """Llama Ollama local para generar guion."""
        try:
            prompt = (
                f"Genera un guion para un video corto de 30-45 segundos sobre '{tema}'. "
                f"El video va a TikTok/YouTube Shorts. Genera exactamente {n} frases cortas, "
                f"impactantes, en español, maximo 15 palabras cada una. "
                f"Formato JSON: {{\"frases\": [\"...\", \"...\"]}}. "
                f"No uses emojis. Solo devuelve el JSON."
            )
            result = subprocess.run(
                ["curl", "-s", "http://localhost:11434/api/generate"],
                input=json.dumps({"model": "qwen2.5:7b", "prompt": prompt, "stream": False}),
                capture_output=True,
                text=True,
                timeout=30,
            )
            data = json.loads(result.stdout)
            texto = data.get("response", "")
            # Extraer JSON del texto
            inicio = texto.find("[")
            fin = texto.rfind("]")
            if inicio != -1 and fin != -1:
                frases = json.loads(texto[inicio:fin+1])
            else:
                frases = [l.strip("- \"\'") for l in texto.split("\n") if l.strip()][:n]

            segmentos = []
            for i, frase in enumerate(frases[:n]):
                palabras = frase.split()
                segmentos.append(Segmento(
                    titulo=f"Parte {i+1}",
                    texto=frase,
                    palabras=palabras,
                ))
            return segmentos if segmentos else None
        except Exception:
            return None

    def _guion_con_plantillas(self, tema: str, n: int) -> List[Segmento]:
        cat = "general"
        if any(x in tema.lower() for x in ["tech", "app", "software", "ia", "ai", "codigo", "programar"]):
            cat = "tecnologia"
        elif any(x in tema.lower() for x in ["dinero", "negocio", "venta", "cliente", "marketing", "monetizar"]):
            cat = "negocios"

        plantilla = self.TEMPLATES[cat]
        frases = random.sample(plantilla, min(n, len(plantilla)))
        if len(frases) < n:
            frases += random.choices(self.TEMPLATES["general"], k=n-len(frases))

        segmentos = []
        for frase in frases:
            texto = frase.format(tema=tema)
            segmentos.append(Segmento(
                titulo="",
                texto=texto,
                palabras=texto.split(),
            ))
        return segmentos

    # ------------------------------------------------------------------
    # Media: video clips o imagenes
    # ------------------------------------------------------------------
    async def descargar_media_pexels(self, query: str, index: int, tipo: str = "video") -> Optional[Path]:
        """Descarga clip de video o foto de Pexels."""
        if not self.pexels_key:
            return None
        cache_key = f"pexels_{tipo}_{query.replace(' ', '_')}_{index}.mp4"
        cache_path = self.cache_dir / cache_key
        if cache_path.exists():
            return cache_path

        try:
            headers = {"Authorization": self.pexels_key}
            async with aiohttp.ClientSession() as session:
                if tipo == "video":
                    url = f"https://api.pexels.com/videos/search?query={query}&per_page=1&orientation=portrait&page={index+1}"
                    async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            videos = data.get("videos", [])
                            if videos:
                                files = videos[0].get("video_files", [])
                                # Elegir HD portrait
                                best = None
                                for f in files:
                                    if f.get("width") and f.get("height"):
                                        if f["width"] < f["height"]:  # portrait
                                            if best is None or f.get("file_type") == "video/mp4":
                                                best = f
                                if not best and files:
                                    best = files[0]
                                if best:
                                    vurl = best["link"]
                                    async with session.get(vurl, timeout=aiohttp.ClientTimeout(total=30)) as vresp:
                                        if vresp.status == 200:
                                            data = await vresp.read()
                                            with open(cache_path, "wb") as f:
                                                f.write(data)
                                            return cache_path
                else:
                    url = f"https://api.pexels.com/v1/search?query={query}&per_page=1&orientation=portrait&page={index+1}"
                    async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            photos = data.get("photos", [])
                            if photos:
                                img_url = photos[0]["src"]["large"]
                                async with session.get(img_url, timeout=aiohttp.ClientTimeout(total=30)) as iresp:
                                    if iresp.status == 200:
                                        data = await iresp.read()
                                        img_path = self.cache_dir / f"pexels_img_{query.replace(' ', '_')}_{index}.jpg"
                                        with open(img_path, "wb") as f:
                                            f.write(data)
                                        return img_path
        except Exception as e:
            print(f"    ⚠️  Pexels error: {e}")
        return None

    async def descargar_imagen_fallback(self, query: str, index: int) -> Optional[Path]:
        """Descarga imagen libre si Pexels falla o no hay key."""
        cache_path = self.cache_dir / f"unsplash_{query.replace(' ', '_')}_{index}_{self.ANCHO}x{self.ALTO}.jpg"
        if cache_path.exists():
            return cache_path
        urls = [
            f"https://picsum.photos/{self.ANCHO}/{self.ALTO}?random={index}",
            f"https://source.unsplash.com/{self.ANCHO}x{self.ALTO}/?{query.replace(' ', ',')}",
        ]
        async with aiohttp.ClientSession() as session:
            for url in urls:
                try:
                    async with session.get(url, allow_redirects=True, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                        if resp.status == 200:
                            data = await resp.read()
                            with open(cache_path, "wb") as f:
                                f.write(data)
                            return cache_path
                except Exception:
                    continue
        return None

    # ------------------------------------------------------------------
    # Audio / TTS
    # ------------------------------------------------------------------
    async def generar_audio(self, texto: str, index: int, voz: str) -> Path:
        voz_id = self.VOCES.get(voz, self.VOCES["colombia"])
        ruta = self.temp_dir / f"audio_{index:03d}.mp3"
        await edge_tts.Communicate(texto, voz_id).save(str(ruta))
        return ruta

    # ------------------------------------------------------------------
    # Slide visual 9:16 con imagen + texto estilo TikTok
    # ------------------------------------------------------------------
    def crear_slide(self, imagen_path: Optional[Path], texto: str, index: int) -> Path:
        """Crea frame 1080x1920 con fondo imagen/video-frame + texto TikTok-style."""
        ancho, alto = self.ANCHO, self.ALTO
        # Fondo
        if imagen_path and imagen_path.exists():
            try:
                bg = Image.open(imagen_path).convert("RGB")
                bg = bg.resize((ancho, alto), Image.Resampling.LANCZOS)
                # Oscurecer para contraste
                overlay = Image.new("RGBA", (ancho, alto), (0, 0, 0, 120))
                bg = Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")
            except Exception:
                bg = None
        else:
            bg = None

        if bg is None:
            # Fondo degradado simple
            bg = Image.new("RGB", (ancho, alto), "#0f0f23")
            draw = ImageDraw.Draw(bg)
            for y in range(alto):
                color = (15, 15, 35 + int(40 * y / alto))
                draw.line([(0, y), (ancho, y)], fill=color)

        draw = ImageDraw.Draw(bg)

        # Cargar fuente
        try:
            fuentes = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            ]
            fuente_path = next((f for f in fuentes if os.path.exists(f)), None)
            fuente = ImageFont.truetype(fuente_path, 72) if fuente_path else ImageFont.load_default()
            fuente_small = ImageFont.truetype(fuente_path, 36) if fuente_path else ImageFont.load_default()
        except Exception:
            fuente = fuente_small = ImageFont.load_default()

        # Barra de progreso arriba
        barra_h = 10
        progreso = (index + 1) / 10
        draw.rectangle([(0, 0), (ancho, barra_h)], fill="white")
        draw.rectangle([(0, 0), (int(ancho * progreso), barra_h)], fill="#ff0050")  # TikTok pink

        # Texto centrado en zona segura (no tan arriba ni tan abajo)
        max_ancho = ancho - 120
        lineas = textwrap.wrap(texto, width=18)
        altura_linea = 90
        altura_total = len(lineas) * altura_linea
        y_base = (alto - altura_total) // 2

        for i, linea in enumerate(lineas):
            bbox = draw.textbbox((0, 0), linea, font=fuente)
            ancho_texto = bbox[2] - bbox[0]
            x = (ancho - ancho_texto) // 2
            y = y_base + i * altura_linea

            # Sombra/Outline
            for dx, dy in [(-3, -3), (3, -3), (-3, 3), (3, 3), (0, 3), (0, -3), (3, 0), (-3, 0)]:
                draw.text((x+dx, y+dy), linea, font=fuente, fill="black")
            draw.text((x, y), linea, font=fuente, fill="white")

        # Guardar
        ruta = self.temp_dir / f"slide_{index:03d}.png"
        bg.save(ruta, quality=95)
        return ruta

    # ------------------------------------------------------------------
    # Ken Burns sobre imagen estatica (si no hay clip de video)
    # ------------------------------------------------------------------
    def ken_burns_segment(self, imagen: Path, audio: Path, duracion: float, output: Path):
        """Crea segmento de video con zoom/pan sutil sobre imagen estatica."""
        # Zoom sutil 1.0 -> 1.15 en toda la duracion, con pan aleatorio
        zx = random.uniform(0.3, 0.7)
        zy = random.uniform(0.3, 0.7)
        vf = (
            f"loop=loop=-1:size=1:start=0,"
            f"zoompan=z='min(zoom+0.0015,1.15)':x='iw*{zx}':y='ih*{zy}':"
            f"d={int(duracion*30)}:s={self.ANCHO}x{self.ALTO}:fps=30"
        )
        cmd = [
            "ffmpeg", "-y",
            "-i", str(imagen),
            "-i", str(audio),
            "-vf", vf,
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-t", str(duracion),
            "-shortest",
            str(output),
        ]
        subprocess.run(cmd, capture_output=True)

    # ------------------------------------------------------------------
    # Video clip segment (si descargo clip real de Pexels)
    # ------------------------------------------------------------------
    def video_clip_segment(self, clip_path: Path, audio: Path, duracion: float, output: Path):
        """Corta/escala un clip de video a 9:16 y le pone el audio."""
        # Escalar y recortar centro a 9:16, duracion exacta
        vf = f"scale=-1:{self.ALTO},crop={self.ANCHO}:{self.ALTO}:(in_w-{self.ANCHO})/2:(in_h-{self.ALTO})/2"
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1",
            "-i", str(clip_path),
            "-i", str(audio),
            "-vf", vf,
            "-c:v", "libx264",
            "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-t", str(duracion),
            "-shortest",
            str(output),
        ]
        subprocess.run(cmd, capture_output=True)

    # ------------------------------------------------------------------
    # Subtitulos estilo TikTok (quemados con drawtext)
    # ------------------------------------------------------------------
    def quemar_subtitulos_segmento(self, video: Path, texto: str, output: Path):
        """Quema subtitulos estilo TikTok sobre un segmento."""
        # Escapar para ffmpeg drawtext
        esc = texto.replace("'", "\\'").replace(":", "\\:").replace("\\", "\\\\")
        # Zona segura: abajo, centrado, letra grande, con caja negra semitransparente
        drawtext = (
            f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
            f"text='{esc}':fontcolor=white:fontsize=56:"
            f"x=(w-text_w)/2:y=h-text_h-180:"
            f"box=1:boxcolor=black@0.6:boxborderw=20"
        )
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video),
            "-vf", drawtext,
            "-c:v", "libx264", "-preset", "fast",
            "-c:a", "copy",
            str(output),
        ]
        subprocess.run(cmd, capture_output=True)

    # ------------------------------------------------------------------
    # Musica de fondo
    # ------------------------------------------------------------------
    async def obtener_musica(self) -> Optional[Path]:
        """Descarga musica libre de derechos de Pixabay (fallback)."""
        cache = self.cache_dir / "bgm_pixabay.mp3"
        if cache.exists():
            return cache
        # Pixabay music no requiere key para preview; usamos un enlace directo conocido de catalogo libre
        # En lugar de robar un enlace, usamos un generador de ruido/tono como fallback si no hay musica local
        return None

    def mezclar_musica(self, video: Path, musica: Path, output: Path, volumen: float = 0.15):
        """Mezcla musica de fondo bajita."""
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video),
            "-i", str(musica),
            "-filter_complex",
            f"[0:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo[va];"
            f"[1:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,volume={volumen}[bg];"
            f"[va][bg]amix=inputs=2:duration=first[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy",
            str(output),
        ]
        subprocess.run(cmd, capture_output=True)

    # ------------------------------------------------------------------
    # Ensamblaje final
    # ------------------------------------------------------------------
    def concatenar(self, segmentos: List[Path], output: Path):
        lista = self.temp_dir / "lista.txt"
        with open(lista, "w") as f:
            for seg in segmentos:
                f.write(f"file '{seg.absolute()}'\n")
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(lista), "-c", "copy", str(output),
        ], capture_output=True)

    # ------------------------------------------------------------------
    # Pipeline principal
    # ------------------------------------------------------------------
    async def generar(self, tema: str, num_slides: int = 5, voz: str = "colombia",
                      subtitulos: bool = True, musica: bool = False, usar_clips: bool = True) -> Path:
        print(f"🎬 Shorts Generator v2 — tema: {tema}")
        print(f"📐 Formato: {self.ANCHO}x{self.ALTO} (9:16)")

        # 1. Guion
        print("📝 Generando guion...")
        segmentos = self.generar_guion(tema, num_slides)
        print(f"✅ {len(segmentos)} segmentos listos")

        # 2. Descargar media en paralelo
        print("🎞️  Buscando media (Pexels o fallback)...")
        media_tasks = []
        for i in range(num_slides):
            if usar_clips and self.pexels_key:
                media_tasks.append(self.descargar_media_pexels(tema, i, "video"))
            else:
                media_tasks.append(self.descargar_imagen_fallback(tema, i))
        media_paths = await asyncio.gather(*media_tasks)

        # 3. Generar audios
        print("🔊 Sintetizando voz...")
        audio_tasks = [self.generar_audio(seg.texto, i, voz) for i, seg in enumerate(segmentos)]
        audio_paths = await asyncio.gather(*audio_tasks)

        # 4. Crear segmentos individuales
        print("🎞️  Renderizando segmentos...")
        segmentos_video = []
        for i, (seg, media, audio) in enumerate(zip(segmentos, media_paths, audio_paths)):
            dur = float(subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
                capture_output=True, text=True,
            ).stdout.strip() or "3")

            print(f"   Segmento {i+1}: {seg.texto[:45]}... ({dur:.1f}s)")

            if media and str(media).endswith(".mp4") and Path(media).exists():
                # Tenemos clip de video real
                raw_seg = self.temp_dir / f"seg_raw_{i:03d}.mp4"
                self.video_clip_segment(media, audio, dur, raw_seg)
            else:
                # Imagen + Ken Burns
                slide = self.crear_slide(media, seg.texto, i)
                raw_seg = self.temp_dir / f"seg_raw_{i:03d}.mp4"
                self.ken_burns_segment(slide, audio, dur, raw_seg)

            if subtitulos and raw_seg.exists():
                final_seg = self.temp_dir / f"seg_final_{i:03d}.mp4"
                self.quemar_subtitulos_segmento(raw_seg, seg.texto, final_seg)
                segmentos_video.append(final_seg)
            else:
                segmentos_video.append(raw_seg)

        # 5. Concatenar
        print("🔗 Uniendo segmentos...")
        temp_concat = self.temp_dir / "concat.mp4"
        self.concatenar(segmentos_video, temp_concat)

        # 6. Musica
        video_final_path = self.output_dir / f"{tema.replace(' ', '_')[:20]}_short.mp4"
        if musica:
            musica_path = await self.obtener_musica()
            if musica_path and musica_path.exists():
                print("🎵 Mezclando musica de fondo...")
                self.mezclar_musica(temp_concat, musica_path, video_final_path)
            else:
                print("⚠️  No se encontro musica de fondo, generando sin musica...")
                subprocess.run(["cp", str(temp_concat), str(video_final_path)])
        else:
            subprocess.run(["cp", str(temp_concat), str(video_final_path)])

        # 7. Metadatos
        if video_final_path.exists():
            size = video_final_path.stat().st_size
            print(f"\n✅ Video listo: {video_final_path}")
            print(f"📦 Tamaño: {size/1024/1024:.1f} MB")
            print(f"🎬 Formato: Vertical 9:16 — listo para TikTok/Reels/Shorts")
        else:
            print("\n❌ Error: no se genero el archivo final")

        return video_final_path


async def main():
    parser = argparse.ArgumentParser(description="Generador de Shorts/Reels 9:16")
    parser.add_argument("tema", help="Tema del video")
    parser.add_argument("--slides", "-s", type=int, default=5, help="Numero de segmentos")
    parser.add_argument("--voz", "-v", choices=list(GeneradorShorts.VOCES.keys()), default="colombia")
    parser.add_argument("--subtitulos", action="store_true", default=True, help="Subtitulos burn-in")
    parser.add_argument("--sin-subtitulos", action="store_true", help="Desactivar subtitulos")
    parser.add_argument("--musica", "-m", action="store_true", help="Musica de fondo")
    parser.add_argument("--pexels-key", default=os.getenv("PEXELS_API_KEY", ""), help="API key Pexels")
    parser.add_argument("--output", "-o", default="videos_generados", help="Carpeta salida")
    args = parser.parse_args()

    gen = GeneradorShorts(output_dir=args.output, pexels_key=args.pexels_key)
    await gen.generar(
        tema=args.tema,
        num_slides=args.slides,
        voz=args.voz,
        subtitulos=not args.sin_subtitulos,
        musica=args.musica,
    )


if __name__ == "__main__":
    asyncio.run(main())
