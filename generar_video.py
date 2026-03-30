#!/usr/bin/env python3
"""
Generador de videos a partir de prompts/temas con audio en español.
Usa herramientas gratuitas: edge-tts (voz), Pillow (imágenes), FFmpeg (video).

Requisitos:
    pip install edge-tts Pillow requests
    sudo apt install ffmpeg  (Linux)
    brew install ffmpeg      (Mac)
    choco install ffmpeg     (Windows)

Uso:
    python generar_video.py "Historia de la pizza" --duracion 30
"""

import argparse
import asyncio
import os
import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional

import edge_tts
from PIL import Image, ImageDraw, ImageFont


class GeneradorVideo:
    """Generador de videos educativos con audio en español."""

    def __init__(self, output_dir: str = "videos_generados"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir = Path(tempfile.mkdtemp())

        # Voces en español disponibles en edge-tts
        self.voces_es = {
            "mujer": "es-ES-ElviraNeural",
            "hombre": "es-ES-AlvaroNeural",
            "mexico": "es-MX-DaliaNeural",
            "argentina": "es-AR-ElenaNeural",
            "colombia": "es-CO-SalomeNeural",
        }

    def generar_guion(self, tema: str, num_segmentos: int = 5) -> List[str]:
        """
        Genera un guion simple basado en el tema.
        En una versión avanzada, aquí integrarías IA para generar mejores guiones.
        """
        guion = [
            f"Bienvenidos. Hoy hablaremos sobre: {tema}.",
            f"El tema de {tema} tiene una rica historia y muchos aspectos interesantes.",
            f"Uno de los puntos más importantes de {tema} es su impacto en la sociedad actual.",
            f"Existen diferentes perspectivas sobre {tema} que vale la pena explorar.",
            f"En resumen, {tema} es un tema fascinante que merece nuestra atención.",
            "Gracias por ver este video. ¡Hasta la próxima!",
        ]
        return guion[:num_segmentos]

    def crear_imagen_slide(
        self,
        texto: str,
        numero: int,
        ancho: int = 1280,
        alto: int = 720,
        color_fondo: Optional[str] = None,
    ) -> Path:
        """Crea una imagen de slide con el texto dado."""
        # Paleta de colores para variedad
        colores = ["#1a1a2e", "#16213e", "#0f3460", "#533483", "#1e3a5f", "#2d1b4e"]
        color_fondo = color_fondo or colores[numero % len(colores)]

        # Crear imagen
        img = Image.new("RGB", (ancho, alto), color_fondo)
        draw = ImageDraw.Draw(img)

        # Intentar cargar fuente, usar default si no existe
        try:
            # Intentar fuentes del sistema comunes
            fuentes_posibles = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "C:/Windows/Fonts/arial.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            ]
            fuente_path = next((f for f in fuentes_posibles if os.path.exists(f)), None)

            if fuente_path:
                fuente_titulo = ImageFont.truetype(fuente_path, 60)
                fuente_texto = ImageFont.truetype(fuente_path, 40)
            else:
                fuente_titulo = ImageFont.load_default()
                fuente_texto = ImageFont.load_default()
        except:
            fuente_titulo = ImageFont.load_default()
            fuente_texto = ImageFont.load_default()

        # Dibujar barra superior
        draw.rectangle([(0, 0), (ancho, 80)], fill="#e94560")

        # Título del slide
        titulo = f"SLIDE {numero + 1}"
        bbox = draw.textbbox((0, 0), titulo, font=fuente_titulo)
        ancho_texto = bbox[2] - bbox[0]
        draw.text(
            ((ancho - ancho_texto) // 2, 10),
            titulo,
            font=fuente_titulo,
            fill="white",
        )

        # Procesar texto principal (word wrap)
        palabras = texto.split()
        lineas = []
        linea_actual = ""

        for palabra in palabras:
            prueba = linea_actual + " " + palabra if linea_actual else palabra
            bbox = draw.textbbox((0, 0), prueba, font=fuente_texto)
            if bbox[2] - bbox[0] <= ancho - 100:
                linea_actual = prueba
            else:
                if linea_actual:
                    lineas.append(linea_actual)
                linea_actual = palabra

        if linea_actual:
            lineas.append(linea_actual)

        # Centrar texto verticalmente
        altura_total = len(lineas) * 60
        y_inicial = (alto - altura_total) // 2

        for i, linea in enumerate(lineas):
            bbox = draw.textbbox((0, 0), linea, font=fuente_texto)
            ancho_linea = bbox[2] - bbox[0]
            x = (ancho - ancho_linea) // 2
            y = y_inicial + i * 60
            draw.text((x, y), linea, font=fuente_texto, fill="white")

        # Guardar imagen
        ruta_imagen = self.temp_dir / f"slide_{numero:03d}.png"
        img.save(ruta_imagen, quality=95)
        return ruta_imagen

    async def generar_audio(self, texto: str, numero: int, voz: str = "mujer") -> Path:
        """Genera archivo de audio usando edge-tts (gratuito)."""
        voz_seleccionada = self.voces_es.get(voz, self.voces_es["mujer"])
        ruta_audio = self.temp_dir / f"audio_{numero:03d}.mp3"

        communicate = edge_tts.Communicate(texto, voz_seleccionada)
        await communicate.save(str(ruta_audio))

        return ruta_audio

    def combinar_audio_video(
        self,
        imagen: Path,
        audio: Path,
        duracion: float,
        output: Path,
    ) -> None:
        """Combina imagen y audio en un segmento de video usando FFmpeg."""
        # Obtener duración real del audio
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
            capture_output=True,
            text=True,
        )
        duracion_audio = float(result.stdout.strip())
        duracion_final = max(duracion, duracion_audio)

        cmd = [
            "ffmpeg",
            "-y",
            "-loop", "1",
            "-i", str(imagen),
            "-i", str(audio),
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-t", str(duracion_final),
            "-vf", "fade=t=out:st=" + str(duracion_final - 0.5) + ":d=0.5",
            "-shortest",
            str(output),
        ]

        subprocess.run(cmd, capture_output=True)

    def concatenar_videos(self, videos: List[Path], output: Path) -> None:
        """Concatena múltiples videos en uno solo."""
        lista_file = self.temp_dir / "lista_videos.txt"
        with open(lista_file, "w") as f:
            for video in videos:
                f.write(f"file '{video.absolute()}'\n")

        cmd = [
            "ffmpeg",
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(lista_file),
            "-c", "copy",
            str(output),
        ]

        subprocess.run(cmd, capture_output=True)

    async def generar_video_completo(
        self,
        tema: str,
        duracion_por_slide: int = 5,
        num_slides: int = 5,
        voz: str = "mujer",
        musica_fondo: bool = False,
    ) -> Path:
        """
        Genera el video completo desde un tema.

        Args:
            tema: El tema o prompt para el video
            duracion_por_slide: Duración en segundos de cada slide
            num_slides: Número de slides a generar
            voz: Voz a usar (mujer, hombre, mexico, argentina, colombia)
            musica_fondo: Agregar música de fondo (requiere archivo de música)

        Returns:
            Ruta al video generado
        """
        print(f"🎬 Generando video sobre: {tema}")
        print(f"📊 Creando {num_slides} slides con voz '{voz}'...")

        # Generar guion
        guion = self.generar_guion(tema, num_slides)

        # Crear slides individuales
        videos_temp = []

        for i, texto in enumerate(guion):
            print(f"  📝 Slide {i+1}/{num_slides}: {texto[:50]}...")

            # Crear imagen
            imagen = self.crear_imagen_slide(texto, i)

            # Generar audio
            print(f"  🔊 Generando audio...")
            audio = await self.generar_audio(texto, i, voz)

            # Combinar
            video_temp = self.temp_dir / f"segmento_{i:03d}.mp4"
            print(f"  🎞️  Creando segmento de video...")
            self.combininar_audio_video(imagen, audio, duracion_por_slide, video_temp)
            videos_temp.append(video_temp)

        # Concatenar todos los segmentos
        print("🔗 Concatenando segmentos...")
        video_final = self.output_dir / f"{tema.replace(' ', '_')[:30]}_{voz}.mp4"
        self.concatenar_videos(videos_temp, video_final)

        # Limpieza opcional (comentar para debug)
        # import shutil
        # shutil.rmtree(self.temp_dir)

        print(f"✅ Video generado: {video_final}")
        return video_final

    def combininar_audio_video(self, imagen, audio, duracion, output):
        """Wrapper para compatibilidad con nombre anterior."""
        return self.combinar_audio_video(imagen, audio, duracion, output)


async def main():
    parser = argparse.ArgumentParser(
        description="Generador de videos con audio en español"
    )
    parser.add_argument("tema", help="Tema o prompt para el video")
    parser.add_argument(
        "--slides", "-s",
        type=int,
        default=5,
        help="Número de slides (default: 5)"
    )
    parser.add_argument(
        "--duracion", "-d",
        type=int,
        default=5,
        help="Duración por slide en segundos (default: 5)"
    )
    parser.add_argument(
        "--voz", "-v",
        choices=["mujer", "hombre", "mexico", "argentina", "colombia"],
        default="mujer",
        help="Voz en español a usar (default: mujer)"
    )
    parser.add_argument(
        "--output", "-o",
        default="videos_generados",
        help="Directorio de salida"
    )

    args = parser.parse_args()

    generador = GeneradorVideo(output_dir=args.output)
    video = await generador.generar_video_completo(
        tema=args.tema,
        num_slides=args.slides,
        duracion_por_slide=args.duracion,
        voz=args.voz,
    )

    print(f"\n🎉 ¡Listo! Tu video está en: {video}")


if __name__ == "__main__":
    asyncio.run(main())
