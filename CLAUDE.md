# CLAUDE.md

Este archivo proporciona orientación a Claude Code (claude.ai/code) cuando trabaje con código en este repositorio.

## Descripción del Proyecto

Generador de videos con voz en español. Scripts de Python que crean videos educativos a partir de temas/prompts con síntesis de voz en español utilizando herramientas gratuitas (Microsoft Edge TTS, imágenes de Unsplash, FFmpeg).

## Dependencias

**Dependencia Externa Crítica:** FFmpeg debe instalarse por separado:

```bash
# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg

# macOS
brew install ffmpeg
```

**Dependencias de Python:**

```bash
pip install -r requirements.txt
```

## Scripts

Dos puntos de entrada principales:

### generar_video.py (Básico)
Generación simple de videos con fondos de slides de colores.

```bash
python generar_video.py "Tema del video" --slides 5 --voz mexico --duracion 5
```

### generar_video_avanzado.py (Recomendado)
Descarga imágenes reales de Unsplash, añade subtítulos, soporta más acentos de voz.

```bash
# Con imágenes y subtítulos
python generar_video_avanzado.py "Los dinosaurios" --slides 6 --voz mexico --subtitulos

# Sin imágenes (fondos de colores simples)
python generar_video_avanzado.py "Tutorial de Python" --slides 4 --voz hombre --sin-imagenes
```

**Opciones de Voz:** `mujer` (España), `hombre` (España), `mexico`, `argentina`, `colombia`, `peru`, `chile`

**Salida:** Todos los videos se guardan en el directorio `videos_generados/`.

## Arquitectura

### Clases Principales

- **`GeneradorVideo`** (generar_video.py:28): Generador básico con fondos de slides de colores
- **`GeneradorVideoAvanzado`** (generar_video_avanzado.py:42): Generador avanzado con descarga de imágenes, soporte de subtítulos y guiones basados en plantillas

### Flujo de Datos

1. **Generación del Guion:** Usa guiones basados en plantillas categorizadas por tipo de tema (educativo/historia/naturaleza)
2. **Descarga de Imágenes:** Descarga desde la API de Unsplash Source o usa Lorem Picsum como respaldo; guarda imágenes en caché en `.cache_imagenes/`
3. **Generación de Audio:** Llamadas asíncronas a `edge_tts` (servicio gratuito de Microsoft Edge TTS)
4. **Creación de Slides:** PIL/Pillow compone imágenes con superposiciones de texto, barras de progreso y cajas redondeadas
5. **Ensamblaje del Video:** Llamadas a FFmpeg mediante subprocesos para concatenar segmentos y quemar subtítulos

### Detalles Clave de Implementación

- **Patrón Asíncrono:** Ambos scripts usan `asyncio` - las funciones principales son asíncronas, envueltas en `asyncio.run()`
- **Carga de Fuentes:** Intenta fuentes del sistema en orden de prioridad (DejaVu, Liberation, Helvetica) con respaldo a la fuente por defecto
- **Formato de Subtítulos:** Genera archivos SRT con tiempo basado en la duración del audio vía `ffprobe`
- **Operaciones de FFmpeg:**
  - Creación de segmentos: códec `libx264`, ajuste `stillimage`, filtro de desvanecimiento
  - Concatenación: Usa enfoque de lista de archivos con `-f concat`
  - Quemado de subtítulos: filtro `-vf subtitles=` con estilo personalizado

## Estructura del Proyecto

```
├── generar_video.py              # Script básico (solo slides de colores)
├── generar_video_avanzado.py     # Script avanzado (imágenes + subtítulos)
├── requirements.txt              # Dependencias Python: edge-tts, Pillow, aiohttp, requests
├── videos_generados/             # Directorio de salida para archivos MP4
└── .cache_imagenes/              # Imágenes en caché de Unsplash
```
