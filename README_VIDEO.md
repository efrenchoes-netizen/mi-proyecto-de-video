# Generador de Videos con Voz en Español

Scripts para crear videos automáticos a partir de temas/prompts con audio en español usando herramientas 100% gratuitas.

## Características

- **Voz en español** con múltiples acentos (España, México, Argentina, Colombia, Perú, Chile)
- **Generación de imágenes** con fondos de Unsplash gratuitos
- **Subtítulos integrados** en el video
- **Sin costos** - usa edge-tts (Microsoft Edge TTS gratuito)
- **Salida profesional** en formato MP4 con FFmpeg

## Requisitos

### 1. FFmpeg (obligatorio)

```bash
# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (con Chocolatey)
choco install ffmpeg
```

### 2. Python + Dependencias

```bash
pip install -r requirements.txt
```

## Uso

### Script Básico

```bash
# Video simple con 5 slides
python generar_video.py "Historia de la pizza"

# Con más slides y voz específica
python generar_video.py "El espacio" --slides 7 --voz mexico --duracion 8
```

**Opciones de voz disponibles:**
- `mujer` - Voz femenina de España
- `hombre` - Voz masculina de España
- `mexico` - Voz femenina mexicana
- `argentina` - Voz femenina argentina
- `colombia` - Voz femenina colombiana

### Script Avanzado (Recomendado)

```bash
# Video con imágenes reales de Unsplash y subtítulos
python generar_video_avanzado.py "Los dinosaurios" --slides 6 --voz mexico --subtitulos

# Sin imágenes (slides simples)
python generar_video_avanzado.py "Tutorial de Python" --slides 4 --voz hombre --sin-imagenes

# Más opciones
python generar_video_avanzado.py "La inteligencia artificial" \
    --slides 8 \
    --voz argentina \
    --subtitulos \
    --output mis_videos
```

## Ejemplos

### Video Educativo
```bash
python generar_video_avanzado.py "Cómo funciona el corazón humano" \
    --slides 7 \
    --voz mexico \
    --subtitulos
```

### Video de Historia
```bash
python generar_video_avanzado.py "La Revolución Francesa" \
    --slides 6 \
    --voz españa \
    --subtitulos
```

### Video de Naturaleza
```bash
python generar_video_avanzado.py "El Amazonas y su biodiversidad" \
    --slides 5 \
    --voz colombia \
    --subtitulos
```

## Salida

Los videos se guardan en la carpeta `videos_generados/` con nombres como:
- `Historia_de_la_pizza_mexico.mp4`
- `El_espacio_argentina.mp4`

Cada video incluye:
- Slides con imágenes de fondo
- Audio con voz natural en español
- Barra de progreso
- Subtítulos (opcional en el avanzado)

## Mejorar el contenido

Los guiones actuales son plantillas genéricas. Para mejores resultados:

1. **Integrar IA**: Modifica `generar_guion()` para usar OpenAI, Claude o similar
2. **Mejores imágenes**: Usa la API de Unsplash o Stability AI
3. **Música de fondo**: Añade pistas libres de derechos de Free Music Archive

## Estructura

```
.
├── generar_video.py              # Script básico
├── generar_video_avanzado.py     # Script con imágenes y subtítulos
├── requirements.txt                # Dependencias
├── README_VIDEO.md               # Este archivo
└── videos_generados/             # Videos de salida
```

## Troubleshooting

### "ffmpeg: command not found"
Instala FFmpeg siguiendo las instrucciones de arriba.

### "No module named 'edge_tts'"
```bash
pip install edge-tts Pillow aiohttp
```

### Imágenes no se descargan
El script automáticamente usa un fallback a slides de colores si falla la descarga.

### Voz no suena natural
Las voces de `edge-tts` son de alta calidad y gratuitas. Prueba diferentes acentos.

## Licencia

Scripts: MIT
Imágenes: Unsplash License (gratuitas para uso)
Voces: Microsoft Edge TTS (gratuita para uso personal)
