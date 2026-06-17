# Generador de Shorts/Reels 9:16

Scripts para crear videos verticales automaticos a partir de temas/prompts con audio en espanol, optimizados para TikTok, Instagram Reels y YouTube Shorts.

## Caracteristicas

- **Formato vertical 9:16** (1080x1920) — nativo para Shorts/Reels/TikTok
- **Voz en espanol** con multiples acentos (Espana, Mexico, Argentina, Colombia, Peru, Chile, Venezuela, Uruguay)
- **Guion AI** via Ollama local (qwen2.5:7b) o plantillas impactantes como fallback
- **Clips HD de Pexels** (video real en movimiento) o imagenes con efecto Ken Burns
- **Subtitulos estilo TikTok** quemados en el video, grandes, con sombra, centrados
- **Musica de fondo** opcional
- **Sin costos** — usa Edge TTS gratuito, Pexels (con API key), imagenes libres

## Requisitos

### 1. FFmpeg (obligatorio)

```bash
# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg

# macOS
brew install ffmpeg
```

### 2. Python + Dependencias

```bash
pip install -r requirements.txt
```

### 3. Ollama local (opcional, para guiones AI)

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:7b
```

## Uso

### Generador v2 — Shorts/Reels 9:16 (recomendado)

```bash
# Basico: 5 segmentos, voz colombiana, subtitulos
python generar_video_v2.py "Trucos de productividad con IA"

# Con mas slides y musica
python generar_video_v2.py "Como ahorrar dinero" --slides 7 --voz mexico --musica

# Sin subtitulos, voz hombre
python generar_video_v2.py "Historia de internet" --slides 6 --voz hombre --sin-subtitulos

# Con API key Pexels (mejor calidad, clips de video reales)
PEXELS_API_KEY="tu_key_aqui" python generar_video_v2.py "Viajes a Bali" --slides 5 --voz argentina
```

### Scripts legacy (experimentos originales)

```bash
# Básico: slides de colores, horizontal 1280x720
python generar_video.py "Historia de la pizza"

# Avanzado: imagenes Unsplash, subtitulos SRT, horizontal
python generar_video_avanzado.py "El espacio" --slides 6 --voz mexico --subtitulos
```

**Opciones de voz v2:**
- `mujer` — Espana femenina
- `hombre` — Espana masculina
- `mexico` — Mexico femenina
- `argentina` — Argentina femenina
- `colombia` — Colombia femenina (default)
- `peru` — Peru femenina
- `chile` — Chile femenina
- `venezuela` — Venezuela femenina
- `uruguay` — Uruguay femenina

## Salida

Los videos se guardan en `videos_generados/` con nombres como:
- `Trucos_de_productividad_short.mp4`
- `Como_ahorrar_dinero_short.mp4`

Formato: **MP4, 1080x1920, H.264, AAC** — listo para subir a TikTok, Reels o Shorts.

## Estructura

```
.
├── generar_video_v2.py           # Generador v2: 9:16, clips, AI guion, TikTok subs
├── generar_video.py                # Script basico legacy (horizontal)
├── generar_video_avanzado.py       # Script avanzado legacy (horizontal)
├── requirements.txt                # Dependencias
├── README_VIDEO.md                 # Este archivo
├── videos_generados/               # Videos de salida
└── .cache_media/                   # Clips e imagenes cacheados
```

## Troubleshooting

### "ffmpeg: command not found"
Instala FFmpeg segun las instrucciones de arriba.

### "No module named 'edge_tts'"
```bash
pip install edge-tts Pillow aiohttp
```

### Ollama no responde (guion con plantillas)
Si Ollama no esta corriendo, el script automaticamente usa plantillas de guion predefinidas. No es un error, el video se genera igual.

### Pexels no devuelve clips
Sin API key de Pexels, usa imagenes de Unsplash/Picsum con efecto Ken Burns (zoom/pan sutil). El resultado sigue siendo profesional.

### Imagenes no se descargan
El script automaticamente usa fondos de gradiente generados localmente como fallback.

## Licencia

Scripts: MIT
Imagenes/Clips: Pexels License, Unsplash License (uso libre)
Voces: Microsoft Edge TTS (gratuita para uso personal)
