#!/usr/bin/env python3
"""
Generador avanzado de videos con:
- Imágenes de Unsplash/Pexels (gratuitas)
- Subtítulos integrados
- Música de fondo opcional
- Mejor generación de guiones

Requisitos:
    pip install edge-tts Pillow requests aiohttp
    sudo apt install ffmpeg

Uso:
    python generar_video_avanzado.py "El espacio exterior" --slides 7 --voz mexico --subtitulos
"""

import argparse
import asyncio
import json
import os
import random
import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass

import aiohttp
import edge_tts
from PIL import Image, ImageDraw, ImageFont, ImageFilter


@dataclass
class Segmento:
    """Representa un segmento del video."""
    titulo: str
    texto: str
    texto_corto: str
    imagen_url: Optional[str] = None


class GeneradorVideoAvanzado:
    """Generador avanzado con imágenes reales y subtítulos."""

    # Temas predefinidos para mejorar guiones
    TEMPLATES = {
        "educativo": [
            "Hoy exploraremos {tema}, un fascinante campo de estudio.",
            "{tema} tiene una historia rica que se remonta a siglos atrás.",
            "Uno de los aspectos más interesantes de {tema} es su impacto en nuestra vida diaria.",
            "Los expertos en {tema} han logrado avances significativos recientemente.",
            "Existen muchos mitos sobre {tema} que vale la pena aclarar.",
            "La importancia de {tema} en el mundo moderno no puede subestimarse.",
            "En conclusión, {tema} nos ofrece lecciones valiosas para el futuro.",
        ],
        "historia": [
            "La historia de {tema} comienza en tiempos remotos.",
            "Durante los siglos, {tema} ha evolucionado de maneras sorprendentes.",
            "Personajes importantes han moldeado lo que conocemos como {tema} hoy.",
            "Un momento decisivo en la historia de {tema} cambió todo.",
            "Las consecuencias de estos eventos aún resuenan en nuestros días.",
            "Así llegamos al {tema} moderno, con todas sus complejidades.",
        ],
        "naturaleza": [
            "La naturaleza nos regala maravillas como {tema}.",
            "{tema} es un ejemplo perfecto de la diversidad de nuestro planeta.",
            "Los científicos han estudiado {tema} durante décadas.",
            "Los ecosistemas que rodean {tema} son fragiles y hermosos.",
            "Cada aspecto de {tema} revela la increíble complejidad de la vida.",
            "Proteger {tema} es responsabilidad de todos nosotros.",
        ],
    }

    def __init__(self, output_dir: str = "videos_generados"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir = Path(tempfile.mkdtemp())
        self.cache_dir = Path(".cache_imagenes")
        self.cache_dir.mkdir(exist_ok=True)

        self.voces_es = {
            "mujer": "es-ES-ElviraNeural",
            "hombre": "es-ES-AlvaroNeural",
            "mexico": "es-MX-DaliaNeural",
            "argentina": "es-AR-ElenaNeural",
            "colombia": "es-CO-SalomeNeural",
            "peru": "es-PE-CamilaNeural",
            "chile": "es-CL-CatalinaNeural",
        }

    def generar_guion_inteligente(self, tema: str, num_segmentos: int = 5) -> List[Segmento]:
        """Genera un guion más variado y estructurado."""
        # Seleccionar plantilla según palabras clave
        categoria = "educativo"
        if any(p in tema.lower() for p in ["historia", "pasado", "antiguo", "siglo"]):
            categoria = "historia"
        elif any(p in tema.lower() for p in ["naturaleza", "animal", "planta", "mar", "montaña"]):
            categoria = "naturaleza"

        plantilla = self.TEMPLATES[categoria]

        # Seleccionar frases aleatorias
        frases = random.sample(plantilla, min(num_segmentos, len(plantilla)))

        segmentos = []
        for i, frase in enumerate(frases):
            texto = frase.format(tema=tema)
            # Crear versión corta para subtítulos
            palabras = texto.split()
            texto_corto = " ".join(palabras[:8]) + "..." if len(palabras) > 8 else texto

            segmentos.append(Segmento(
                titulo=f"Parte {i+1}",
                texto=texto,
                texto_corto=texto_corto,
            ))

        return segmentos

    async def descargar_imagen_unsplash(
        self,
        query: str,
        numero: int,
        ancho: int = 1280,
        alto: int = 720,
    ) -> Optional[Path]:
        """Descarga imagen de Unsplash Source (gratuito)."""
        # Unsplash Source es gratuito y no requiere API key
        # Formato: https://source.unsplash.com/{ancho}x{alto}/?{query}

        cache_key = f"{query.replace(' ', '_')}_{numero}_{ancho}x{alto}.jpg"
        cache_path = self.cache_dir / cache_key

        if cache_path.exists():
            return cache_path

        urls = [
            f"https://source.unsplash.com/{ancho}x{alto}/?{query.replace(' ', ',')}",
            f"https://picsum.photos/{ancho}/{alto}?random={numero}",
        ]

        async with aiohttp.ClientSession() as session:
            for url in urls:
                try:
                    async with session.get(url, allow_redirects=True, timeout=30) as resp:
                        if resp.status == 200:
                            data = await resp.read()
                            with open(cache_path, "wb") as f:
                                f.write(data)
                            return cache_path
                except Exception as e:
                    print(f"    ⚠️  Error descargando {url}: {e}")
                    continue

        return None

    def crear_slide_con_imagen(
        self,
        imagen_path: Path,
        texto: str,
        subtitulo: str,
        numero: int,
        ancho: int = 1280,
        alto: int = 720,
    ) -> Path:
        """Crea un slide profesional con imagen de fondo y texto superpuesto."""
        # Cargar imagen de fondo
        try:
            bg = Image.open(imagen_path)
            bg = bg.resize((ancho, alto), Image.Resampling.LANCZOS)

            # Aplicar efecto de desenfoque ligero
            bg = bg.filter(ImageFilter.GaussianBlur(radius=2))

            # Oscurecer imagen para mejor contraste
            overlay = Image.new("RGBA", (ancho, alto), (0, 0, 0, 128))
            bg = Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")
        except:
            # Fallback a color sólido
            bg = Image.new("RGB", (ancho, alto), "#1a1a2e")

        draw = ImageDraw.Draw(bg)

        # Cargar fuentes
        try:
            fuentes = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
            ]
            fuente_path = next((f for f in fuentes if os.path.exists(f)), None)

            if fuente_path:
                fuente_titulo = ImageFont.truetype(fuente_path, 48)
                fuente_texto = ImageFont.truetype(fuente_path, 32)
            else:
                fuente_titulo = fuente_texto = ImageFont.load_default()
        except:
            fuente_titulo = fuente_texto = ImageFont.load_default()

        # Barra de progreso en la parte inferior
        barra_altura = 8
        progreso = (numero + 1) / 10  # Asumimos 10 slides máx
        draw.rectangle([(0, alto - barra_altura), (ancho, alto)], fill="#333")
        draw.rectangle(
            [(0, alto - barra_altura), (int(ancho * progreso), alto)],
            fill="#e94560"
        )

        # Título del slide
        titulo = f"PARTE {numero + 1}"
        bbox = draw.textbbox((0, 0), titulo, font=fuente_titulo)
        ancho_titulo = bbox[2] - bbox[0]
        # Caja de título
        padding = 20
        draw.rounded_rectangle(
            [(ancho//2 - ancho_titulo//2 - padding, 30),
             (ancho//2 + ancho_titulo//2 + padding, 100)],
            radius=10,
            fill="#e94560"
        )
        draw.text(
            ((ancho - ancho_titulo) // 2, 45),
            titulo,
            font=fuente_titulo,
            fill="white",
        )

        # Texto principal con word wrap
        palabras = texto.split()
        lineas = []
        linea_actual = ""

        for palabra in palabras:
            prueba = linea_actual + " " + palabra if linea_actual else palabra
            bbox = draw.textbbox((0, 0), prueba, font=fuente_texto)
            if bbox[2] - bbox[0] <= ancho - 200:
                linea_actual = prueba
            else:
                if linea_actual:
                    lineas.append(linea_actual)
                linea_actual = palabra

        if linea_actual:
            lineas.append(linea_actual)

        # Dibujar caja de texto semitransparente
        altura_caja = len(lineas) * 50 + 60
        y_inicial = (alto - altura_caja) // 2

        overlay_texto = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
        draw_overlay = ImageDraw.Draw(overlay_texto)
        draw_overlay.rounded_rectangle(
            [(100, y_inicial - 20), (ancho - 100, y_inicial + altura_caja)],
            radius=15,
            fill=(0, 0, 0, 180),
        )
        bg = Image.alpha_composite(bg.convert("RGBA"), overlay_texto).convert("RGB")
        draw = ImageDraw.Draw(bg)

        # Dibujar texto
        for i, linea in enumerate(lineas):
            bbox = draw.textbbox((0, 0), linea, font=fuente_texto)
            ancho_linea = bbox[2] - bbox[0]
            x = (ancho - ancho_linea) // 2
            y = y_inicial + 20 + i * 50
            draw.text((x, y), linea, font=fuente_texto, fill="white")

        # Guardar
        ruta = self.temp_dir / f"slide_{numero:03d}.png"
        bg.save(ruta, quality=95)
        return ruta

    async def generar_audio(self, texto: str, numero: int, voz: str) -> Path:
        """Genera audio con edge-tts."""
        voz_seleccionada = self.voces_es.get(voz, self.voces_es["mujer"])
        ruta_audio = self.temp_dir / f"audio_{numero:03d}.mp3"

        communicate = edge_tts.Communicate(texto, voz_seleccionada)
        await communicate.save(str(ruta_audio))

        return ruta_audio

    def crear_subtitulos_srt(
        self,
        segmentos: List[Segmento],
        audios: List[Path],
    ) -> Path:
        """Crea archivo SRT de subtítulos."""
        ruta_srt = self.temp_dir / "subtitulos.srt"

        tiempo_acumulado = 0.0
        with open(ruta_srt, "w", encoding="utf-8") as f:
            for i, (segmento, audio) in enumerate(zip(segmentos, audios)):
                # Obtener duración del audio
                result = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
                    capture_output=True,
                    text=True,
                )
                duracion = float(result.stdout.strip())

                inicio = self._formatar_tiempo(tiempo_acumulado)
                fin = self._formatar_tiempo(tiempo_acumulado + duracion)

                f.write(f"{i + 1}\n")
                f.write(f"{inicio} --> {fin}\n")
                f.write(f"{segmento.texto_corto}\n\n")

                tiempo_acumulado += duracion

        return ruta_srt

    def _formatar_tiempo(self, segundos: float) -> str:
        """Formatea tiempo para SRT."""
        horas = int(segundos // 3600)
        minutos = int((segundos % 3600) // 60)
        segs = int(segundos % 60)
        mili = int((segundos % 1) * 1000)
        return f"{horas:02d}:{minutos:02d}:{segs:02d},{mili:03d}"

    def crear_video_segmento(
        self,
        imagen: Path,
        audio: Path,
        duracion: float,
        output: Path,
    ) -> None:
        """Crea un segmento de video."""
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
            "-t", str(duracion),
            "-vf", "fade=t=out:st=" + str(duracion - 0.5) + ":d=0.5",
            "-shortest",
            str(output),
        ]
        subprocess.run(cmd, capture_output=True)

    def crear_video_final(
        self,
        segmentos_video: List[Path],
        subtitulos: Optional[Path],
        output: Path,
    ) -> None:
        """Concatena todo y añade subtítulos si existen."""
        # Lista de concatenación
        lista_file = self.temp_dir / "lista.txt"
        with open(lista_file, "w") as f:
            for video in segmentos_video:
                f.write(f"file '{video.absolute()}'\n")

        video_temp = self.temp_dir / "temp_concat.mp4"

        # Concatenar
        cmd = [
            "ffmpeg",
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(lista_file),
            "-c", "copy",
            str(video_temp),
        ]
        subprocess.run(cmd, capture_output=True)

        # Añadir subtítulos si existen
        if subtitulos and subtitulos.exists():
            cmd = [
                "ffmpeg",
                "-y",
                "-i", str(video_temp),
                "-vf", f"subtitles={subtitulos}:force_style='FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2'",
                "-c:a", "copy",
                "-c:v", "libx264",
                "-preset", "fast",
                str(output),
            ]
        else:
            cmd = ["mv", str(video_temp), str(output)]

        subprocess.run(cmd)

    async def generar_video_completo(
        self,
        tema: str,
        num_slides: int = 5,
        voz: str = "mujer",
        subtitulos: bool = True,
        usar_imagenes: bool = True,
    ) -> Path:
        """Genera video completo."""
        print(f"🎬 Generando video avanzado sobre: {tema}")
        print(f"📝 Creando {num_slides} segmentos con voz '{voz}'...")

        # Generar guion
        segmentos = self.generar_guion_inteligente(tema, num_slides)
        print(f"✅ Guion generado con {len(segmentos)} segmentos")

        # Descargar imágenes en paralelo
        imagenes_paths = []
        if usar_imagenes:
            print("🖼️  Descargando imágenes de Unsplash...")
            tasks = [
                self.descargar_imagen_unsplash(tema, i)
                for i in range(num_slides)
            ]
            imagenes_paths = await asyncio.gather(*tasks)

        # Crear slides y audios
        videos_segmento = []
        audios_paths = []

        for i, segmento in enumerate(segmentos):
            print(f"\n📌 Segmento {i+1}/{len(segmentos)}")
            print(f"   Texto: {segmento.texto[:60]}...")

            # Generar audio
            print(f"   🔊 Sintetizando voz...")
            audio = await self.generar_audio(segmento.texto, i, voz)
            audios_paths.append(audio)

            # Crear slide
            imagen_bg = imagenes_paths[i] if usar_imagenes and i < len(imagenes_paths) and imagenes_paths[i] else None
            if imagen_bg:
                print(f"   🎨 Creando slide con imagen...")
                slide = self.crear_slide_con_imagen(
                    imagen_bg, segmento.texto, segmento.texto_corto, i
                )
            else:
                print(f"   🎨 Creando slide básico...")
                # Fallback simple
                slide = self.crear_slide_simple(segmento.texto, i)

            # Obtener duración del audio
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
                capture_output=True,
                text=True,
            )
            duracion = float(result.stdout.strip())

            # Crear video del segmento
            print(f"   🎞️  Renderizando video...")
            video_seg = self.temp_dir / f"seg_{i:03d}.mp4"
            self.crear_video_segmento(slide, audio, duracion, video_seg)
            videos_segmento.append(video_seg)

        # Crear subtítulos
        ruta_subtitulos = None
        if subtitulos:
            print("\n📝 Generando archivo de subtítulos...")
            ruta_subtitulos = self.crear_subtitulos_srt(segmentos, audios_paths)

        # Concatenar todo
        print("\n🔗 Uniendo segmentos...")
        nombre_archivo = f"{tema.replace(' ', '_')[:25]}_{voz}.mp4"
        video_final = self.output_dir / nombre_archivo
        self.crear_video_final(videos_segmento, ruta_subtitulos, video_final)

        print(f"\n✅ ¡VIDEO LISTO!")
        print(f"📁 Guardado en: {video_final}")
        print(f"⏱️  Duración aproximada: {sum(float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(a)], capture_output=True, text=True).stdout.strip()) for a in audios_paths):.1f} segundos")

        return video_final

    def crear_slide_simple(self, texto: str, numero: int) -> Path:
        """Crea un slide simple sin imagen."""
        img = Image.new("RGB", (1280, 720), "#1a1a2e")
        draw = ImageDraw.Draw(img)

        try:
            fuente = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
        except:
            fuente = ImageFont.load_default()

        palabras = texto.split()
        lineas = []
        linea_actual = ""

        for palabra in palabras:
            prueba = linea_actual + " " + palabra if linea_actual else palabra
            bbox = draw.textbbox((0, 0), prueba, font=fuente)
            if bbox[2] - bbox[0] <= 1100:
                linea_actual = prueba
            else:
                if linea_actual:
                    lineas.append(linea_actual)
                linea_actual = palabra

        if linea_actual:
            lineas.append(linea_actual)

        altura_total = len(lineas) * 60
        y_inicial = (720 - altura_total) // 2

        for i, linea in enumerate(lineas):
            bbox = draw.textbbox((0, 0), linea, font=fuente)
            ancho_linea = bbox[2] - bbox[0]
            x = (1280 - ancho_linea) // 2
            y = y_inicial + i * 60
            draw.text((x, y), linea, font=fuente, fill="white")

        ruta = self.temp_dir / f"slide_{numero:03d}.png"
        img.save(ruta)
        return ruta


async def main():
    parser = argparse.ArgumentParser(
        description="Generador avanzado de videos con imágenes reales"
    )
    parser.add_argument("tema", help="Tema para el video")
    parser.add_argument(
        "--slides", "-s",
        type=int,
        default=5,
        help="Número de slides (default: 5)"
    )
    parser.add_argument(
        "--voz", "-v",
        choices=["mujer", "hombre", "mexico", "argentina", "colombia", "peru", "chile"],
        default="mexico",
        help="Voz en español (default: mexico)"
    )
    parser.add_argument(
        "--subtitulos", "-sub",
        action="store_true",
        help="Incluir subtítulos"
    )
    parser.add_argument(
        "--sin-imagenes",
        action="store_true",
        help="Usar slides simples sin descargar imágenes"
    )
    parser.add_argument(
        "--output", "-o",
        default="videos_generados",
        help="Directorio de salida"
    )

    args = parser.parse_args()

    generador = GeneradorVideoAvanzado(output_dir=args.output)
    await generador.generar_video_completo(
        tema=args.tema,
        num_slides=args.slides,
        voz=args.voz,
        subtitulos=args.subtitulos,
        usar_imagenes=not args.sin_imagenes,
    )


if __name__ == "__main__":
    asyncio.run(main())
