# Guía de producción de Aerovivid

Videos cortos verticales en inglés, en caricatura 2D. Todo se dibuja con código.

## Preparar
`bash kit/setup.sh ~/trabajo && cd ~/trabajo`

- `carto.py`: motor. Mapas con banderas (`Scene`), caras (`face`), humo (`poof`), textos (`put`, `captions`), sonido (`Mix`), video (`film`) y hoja de revisión (`sheet`).
- `voz.py`: `build([(frase, velocidad, pausa), ...], "nombre")` crea `nombre.wav` y `nombre.json` con los tiempos.
- `n1.py` (mapas con banderas), `n2.py` (proceso natural), `n4.py` (personaje y cuerpo): ejemplos completos. Copia el más parecido al tema nuevo. `v24.py` genera las voces de n2 y n4.
- `python3 nX.py s` saca una hoja de fotogramas; `python3 nX.py f` hace el video.

## Formato que funciona
- 1080x1920, 30 fps, 22 a 32 segundos.
- 0-2 s: pregunta o afirmación que suene imposible, ya con acción.
- Un cambio visual cada 2-3 s, con escala creciente.
- El dato o giro más fuerte cerca del final; cierre gracioso o que regrese al inicio.
- Subtítulos de máximo 3 palabras, con la palabra dicha en amarillo.
- Texto y caras entre y=200 y y=1450; abajo tapa la interfaz de la app.

## Reglas
- Personajes, música y dibujos originales. Nada de personajes, logos, clips o música de otros.
- No copiar guiones de otros videos: solo aprender de su estructura.
- Cada dato se verifica en una fuente confiable abierta. Si hay duda, se descarta.
- Nada de personas reales, política, guerras actuales, tragedias, consejos médicos ni contenido sexual o violento.
- Si se habla de sustancias: solo ciencia, riesgos y recuperación, sin dosis ni formas de uso.

## Revisar antes de entregar
1. Mirar la hoja de fotogramas: textos cortados, caras tapadas, elementos fuera de cuadro.
2. Comprobar duración, tamaño y volumen (`ffmpeg -af volumedetect`).
3. No decir que se escuchó la voz: no se puede oír.

## Error común
En cairo, escalar a 0 rompe el video. Usa como mínimo 0.001.
