<p align="center">
  <img src="docs/imagenes/portada.gif" alt="Darchenco: ocho perritos en pixel art caminando por el escritorio" width="100%">
</p>

<p align="center">
  <b>Asistente de voz para Windows con forma de perrito pixel art.</b><br>
  Vive en tu escritorio, responde a su nombre y hace cosas en tu PC. Funciona en tu equipo, sin cuentas ni suscripciones.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/PySide6-Qt-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PySide6">
  <img src="https://img.shields.io/badge/Windows-11-0078D4?style=for-the-badge" alt="Windows 11">
  <img src="https://img.shields.io/badge/IA-local%20con%20Ollama-222222?style=for-the-badge&logo=ollama&logoColor=white" alt="IA local con Ollama">
</p>

<p align="center">
  <a href="#qué-hace">Qué hace</a> ·
  <a href="#instalación">Instalación</a> ·
  <a href="#cómo-hablarle">Cómo hablarle</a> ·
  <a href="#los-perros">Los perros</a> ·
  <a href="#configuración">Configuración</a> ·
  <a href="#privacidad">Privacidad</a> ·
  <a href="#cómo-está-hecho">Cómo está hecho</a>
</p>

---

## Qué hace

![El perrito escucha, piensa y responde](docs/imagenes/conversacion.png)

- **Conversa en español.** Dices «Darchenco» y le hablas. Contesta con voz y con un globo de texto.
- **Maneja el PC.** Abre y cierra programas, mueve ventanas, controla el volumen y la música, y bloquea el equipo.
- **Te avisa.** Temporizadores, alarmas y recordatorios que se conservan aunque cierres el programa.
- **Te informa.** Hora, fecha, clima de tu ciudad y estado de la memoria y el disco.
- **Hace compañía.** Pasea por la barra de tareas, se sube a las ventanas, se deja acariciar y se duerme si no le haces caso.
- **No estorba.** Se esconde cuando un juego o un vídeo ocupa toda la pantalla.

## Instalación

### Requisitos

| Qué | Detalle |
|---|---|
| Sistema | Windows 11 |
| [uv](https://docs.astral.sh/uv/) | Instala Python 3.12 y las dependencias |
| [Ollama](https://ollama.com/) | Ejecuta el modelo de conversación en tu PC |
| Espacio | Unos 750 MB para oído y voz, y 3,3 GB para el modelo recomendado |
| Micrófono y altavoces | Los que Windows tenga como predeterminados |

Se desarrolló en un Intel i5-10400 con 16 GB de RAM y una GTX 1060 de 6 GB. El oído y la voz usan el procesador; el modelo de conversación usa la gráfica si cabe en ella.

### Pasos

1. Descarga el proyecto:

   ```powershell
   git clone https://github.com/luis3698/Darchenco.git
   cd Darchenco
   ```

2. Instala las dependencias:

   ```powershell
   uv sync
   ```

3. Descarga los modelos de oído y voz:

   ```powershell
   uv run python descargar_modelos.py
   ```

4. Descarga el modelo de conversación:

   ```powershell
   ollama pull qwen3.5:4b
   ```

5. Ábrelo:

   ```powershell
   uv run python -m darchenco
   ```

El perrito aparece sobre la barra de tareas y su cara, junto al reloj. Para cerrarlo, haz clic derecho en ese icono y elige **Salir**.

> [!NOTE]
> Sin Ollama siguen funcionando las órdenes (programas, volumen, avisos, clima...). Solo se pierde la conversación libre.

## Cómo hablarle

Hay tres maneras de empezar:

1. Di **«Darchenco»** seguido de lo que quieras.
2. Haz **clic en el perrito** y habla.
3. Elige **Hablarle ahora** en el menú del icono.

Después de responder sigue atento **8 segundos**, así que puedes continuar sin repetir su nombre. Para callarlo, di **«Darchenco, para»**.

### Órdenes

Las órdenes se reconocen con reglas, sin pasar por la IA: son rápidas y no dependen de internet, salvo el clima y las búsquedas.

| Para | Ejemplos |
|---|---|
| **Programas** | «Abre Spotify» · «Abre el bloc de notas» · «Cierra Word» · «Abre YouTube» |
| **Ventanas** | «Minimiza Chrome» · «Maximiza la ventana» · «Cambia a Spotify» · «Pon Chrome a la izquierda» · «Minimiza todo» · «Restaura las ventanas» · «¿Qué ventanas hay abiertas?» |
| **Sonido y música** | «Sube el volumen» · «Silencia el sonido» · «Pausa la música» · «Siguiente canción» |
| **Temporizadores** | «Pon un temporizador de 10 minutos» · «¿Cuánto tiempo falta?» · «Cancela el temporizador» |
| **Alarmas** | «Pon una alarma a las 7 de la mañana» · «Despiértame a las 6 de la mañana» |
| **Recordatorios** | «Recuérdame a las 8 de la noche sacar la basura» · «¿Qué recordatorios tengo?» |
| **Clima** | «¿Qué clima hace?» · «¿Qué clima hace mañana en Medellín?» · «Mi ciudad es Cali» |
| **Hora y fecha** | «¿Qué hora es?» · «¿Qué día es hoy?» |
| **Equipo** | «¿Cómo está el PC?» · «¿Cuánto espacio queda?» · «Bloquea el PC» |
| **Internet** | «Busca recetas de arroz» |
| **Ayuda** | «¿Qué puedes hacer?» |

Lo que no es una orden se convierte en conversación con el modelo que hayas elegido.

### Buenas costumbres que ya trae

- Cerrar un programa equivale a pulsar la **X**: puede preguntarte si quieres guardar. Nunca lo cierra a la fuerza.
- La IA **solo conversa**. No puede ejecutar acciones ni comandos por su cuenta.
- Los avisos suenan mientras Darchenco esté abierto.

## Los perros

Doce razas, cada una con dos o tres colores: **31 combinaciones**.

![Las doce razas con sus colores](docs/imagenes/razas.png)

Cada raza tiene su carácter, que multiplica los ajustes que elijas:

| Raza | Pasea | Velocidad | Sueño |
|---|:---:|:---:|:---:|
| Shiba | ×1,0 | ×1,0 | ×1,0 |
| Chihuahua | ×1,3 | ×1,2 | ×0,9 |
| Salchicha | ×0,9 | ×0,8 | ×1,2 |
| Pug | ×0,6 | ×0,7 | ×2,0 |
| Corgi | ×1,3 | ×1,1 | ×1,0 |
| Golden retriever | ×1,1 | ×1,0 | ×1,0 |
| Husky siberiano | ×1,8 | ×1,4 | ×0,6 |
| Labrador | ×1,2 | ×1,0 | ×1,1 |
| Pastor alemán | ×1,2 | ×1,2 | ×0,7 |
| Rottweiler | ×0,8 | ×0,9 | ×1,1 |
| Dálmata | ×1,6 | ×1,3 | ×0,7 |
| Pastor ganadero australiano | ×1,7 | ×1,4 | ×0,6 |

Con más sueño se duerme antes: el pug es el más dormilón y el husky, el que más pasea.

### Animaciones

Todos comparten 15 animaciones. Puedes verlas en el menú, en **Ver animaciones**.

![Las quince animaciones del shiba](docs/imagenes/animaciones.gif)

### Con el ratón

- **Clic:** te escucha.
- **Arrastrar:** lo llevas colgado y lo sueltas donde quieras.
- **Pasar el ratón por encima, de lado a lado:** lo acaricias.

## Configuración

Todo se cambia desde la ventana de ajustes y **se guarda al momento**. Se abre con clic derecho en el icono junto al reloj, **Ajustes**.

### Menú del icono

<p align="center">
  <img src="docs/imagenes/menu.png" alt="Menú del icono de Darchenco">
</p>

| Opción | Qué hace |
|---|---|
| **Ocultar / Mostrar** | Esconde o enseña al perrito |
| **No molestar** | Lo esconde hasta que lo desmarques. Si el micrófono está encendido, sigue escuchando |
| **Dormir / Despertar** | Lo manda a dormir o lo despierta |
| **Ver animaciones** | Reproduce cualquiera de las 15 |
| **Hablarle ahora** | Te escucha sin decir su nombre |
| **Micrófono** | Enciende o apaga la escucha |
| **Voz** | Si la apagas, contesta solo con el globo |
| **Permisos** | Todavía no disponible |
| **Iniciar con Windows** | Lo abre al encender el PC |
| **Ajustes** | Abre la ventana de ajustes |
| **Salir** | Cierra Darchenco |

### Tu perro

![Ajustes: galería de perros, color y nombre](docs/imagenes/ajustes-perro.png)

| Ajuste | De fábrica | Qué hace |
|---|---|---|
| **Galería** | Shiba | Elige la raza |
| **Color** | Naranja | Los dos o tres colores de esa raza |
| **Nombre** | Vacío | Un nombre por raza, de hasta 20 letras. Es de adorno: siempre responde a «Darchenco» |
| **Carácter propio** | Sí | Aplica los multiplicadores de la tabla anterior. Apagado, todas las razas se comportan igual |
| **Perro sorpresa cada día** | No | Cada día sale una raza distinta. Mientras está puesto no se puede elegir perro ni color |

### Perrito

![Ajustes: tamaño, velocidad y conducta](docs/imagenes/ajustes-perrito.png)

| Ajuste | De fábrica | Opciones | Qué hace |
|---|---|---|---|
| **Tamaño** | Mediano | Pequeño (48 px), Mediano (96 px), Grande (144 px) | Lado del dibujo en pantalla |
| **Velocidad** | 60 | De 20 a 200 píxeles por segundo | Lo rápido que camina |
| **Cuánto pasea** | Normal | Poco, Normal, Mucho | Con qué frecuencia sale a andar |
| **Se duerme si no le haces caso en** | 10 minutos | De 1 a 120 minutos | Tiempo sin atenderlo antes de dormirse |
| **Subirse a las ventanas** | Sí | Sí o no | Camina también por el borde superior de las ventanas |
| **Mostrar lo que dice en un globo** | Sí | Sí o no | Escribe sus respuestas |
| **Esconderse cuando algo ocupe toda la pantalla** | Sí | Sí o no | Desaparece en juegos y vídeos, y vuelve al salir |

### Asistente

![Ajustes: ciudad, modelos y avisos](docs/imagenes/ajustes-asistente.png)

| Ajuste | De fábrica | Qué hace |
|---|---|---|
| **Tu ciudad** | Vacío | La que usa cuando preguntas por el clima. También vale decir «Mi ciudad es...» |
| **Modelo en tu PC** | `qwen3.5:4b` | Lista los modelos que tengas en Ollama |
| **Modelo en internet** | Ninguno | Usa un servicio en línea para conversar. Si falla, sigue con el de tu PC |
| **Clave** | Vacío | La del servicio elegido. Pégala y pulsa Intro |
| **Avisar si la memoria o el disco se llenan** | Sí | Avisa con la memoria al 92 % o con menos de 10 GB libres en el disco del sistema |
| **Usar siempre el oído preciso** | No | Transcribe siempre con el modelo grande. Apagado, solo lo usa cuando no entiende una orden a la primera |
| **Iniciar con Windows** | No | Apunta a la carpeta desde la que lo activas: si mueves el proyecto, vuelve a marcarlo |

#### Elegir modelo

| Modelo | Tamaño | Para quién |
|---|---|---|
| `qwen3.5:4b` | 3,3 GB | El recomendado: cabe en una gráfica de 6 GB y empieza a contestar en unos 0,3 s |
| `gemma4:12b-it-qat` | 8,5 GB | Mejores respuestas a cambio de más espera |

Cualquier otro que instales con `ollama pull` aparece en la lista.

#### Usar un modelo en internet

1. Crea una clave en [Groq](https://console.groq.com/keys), [Google Gemini](https://aistudio.google.com/apikey) u [OpenRouter](https://openrouter.ai/keys). Los tres tienen un nivel gratuito con límites de uso.
2. En **Ajustes, Asistente**, elige el servicio en **Modelo en internet**.
3. Pega la clave en **Clave** y pulsa Intro.

| Servicio | Modelo que usa |
|---|---|
| Groq | `openai/gpt-oss-120b` |
| Google Gemini | `gemini-flash-latest` |
| OpenRouter | `openrouter/free` |

### Sistema

![Ajustes: carpeta de datos y restablecer](docs/imagenes/ajustes-sistema.png)

- **Abrir carpeta de datos:** abre `%APPDATA%\Darchenco`.
- **Restablecer ajustes:** vuelve a los de fábrica y borra los nombres de tus perros. Pide confirmación.

### Archivos y variables de entorno

| Archivo de `%APPDATA%\Darchenco` | Contenido |
|---|---|
| `ajustes.json` | Todos los ajustes. Si se daña, se guarda una copia y se usan los de fábrica |
| `avisos.json` | Temporizadores, alarmas y recordatorios pendientes |
| `claves.json` | Claves de los servicios en línea, **sin cifrar** |
| `registro.log` | Errores y las frases que se le dirigen, para saber qué entiende mal |

| Variable | Para qué sirve |
|---|---|
| `DARCHENCO_DATOS` | Usa otra carpeta de datos |
| `DARCHENCO_MODELOS` | Usa otra carpeta para los modelos de oído y voz |
| `DARCHENCO_SIN_VOZ=1` | Abre el perrito sin micrófono ni voz |

### Cambios en el código

| Quiero cambiar | Dónde |
|---|---|
| El nombre con el que te saluda («Luis») | `darchenco/app.py` e `INSTRUCCION` en `darchenco/habla/cerebro.py` |
| La personalidad | `INSTRUCCION` en `darchenco/habla/cerebro.py` |
| La voz | `VOZ` en `darchenco/habla/rutas.py`, con cualquier voz de [Piper](https://huggingface.co/rhasspy/piper-voices) |
| Los apodos de programas y páginas | `CONOCIDOS` y `APODOS` en `darchenco/habla/ordenes.py` |
| Añadir una raza | Un archivo en `darchenco/dibujos/perros/`, una línea en `PIEZAS` y otra en `RAZAS` |

## Privacidad

- El audio se procesa en memoria, en tu PC, y **no se guarda**.
- De fábrica, la conversación tampoco sale del equipo.
- Salen a internet solo estas cosas: el nombre de tu ciudad al pedir el clima ([Open-Meteo](https://open-meteo.com/)), lo que pides buscar en Google y, **si activas un modelo en internet**, la conversación con ese servicio.
- `claves.json` y `registro.log` son texto normal. No los compartas.

## Cómo está hecho

```mermaid
flowchart TD
    M[Micrófono] --> V[Detector de voz<br>Silero]
    V --> O[Oído<br>Whisper]
    O --> N{¿Dijo<br>Darchenco?}
    N -- No --> X[Se descarta]
    N -- Sí --> R{¿Es una<br>orden?}
    R -- Sí --> A[Acción en Windows]
    R -- No --> I[Modelo de lenguaje<br>Ollama o en línea]
    A --> H[Voz con Piper<br>y globo de texto]
    I --> H
```

- **Oído en dos pasos.** Primero transcribe el modelo `base`, más rápido. Si la frase iba para él y no se entiende como orden, la repite el modelo `small`, más preciso.
- **Nombre por sonido.** «Darchenco» se reconoce por parecido fonético, así que admite pequeñas diferencias de pronunciación.
- **Cancelación de eco.** Evita que se responda a sí mismo por los altavoces.
- **Consumo.** Paseando usa menos del 1 % del procesador y dormido, casi nada (medido sin la escucha por voz).

| Pieza | Tecnología |
|---|---|
| Ventanas, icono y animación | PySide6 (Qt) |
| Detección de voz | pysilero-vad |
| Voz a texto | faster-whisper |
| Texto a voz | Piper, voz `es_AR-daniela-high` |
| Eco y audio | livekit, sounddevice |
| Conversación | Ollama o servicios compatibles con OpenAI |
| Búsqueda aproximada | RapidFuzz |
| Dibujos | Pillow; se generan por código |

### Estructura

```
Darchenco
├── darchenco/              Programa
│   ├── app.py              Une todas las piezas
│   ├── mascota.py          Conducta y movimiento del perrito
│   ├── ventana.py          Perrito en pantalla
│   ├── globo.py            Globo de texto
│   ├── icono.py            Icono y menú junto al reloj
│   ├── panel.py            Ventana de ajustes
│   ├── ajustes.py          Leer, validar y guardar ajustes
│   ├── razas.py            Catálogo de perros
│   ├── dibujos/            Dibujos y el código que los genera
│   └── habla/              Oído, voz, órdenes, avisos, clima y modelos
├── docs/                   Imágenes de este documento y su generador
├── prueba-voz/             Prototipo inicial de voz, y carpeta de los modelos
├── tests/                  Pruebas automáticas
├── arrancar.pyw            Arranque sin consola
└── descargar_modelos.py    Descarga los modelos de oído y voz
```

### Pruebas

```powershell
uv run pytest -q
```

Son más de 1500 y no usan el micrófono ni los altavoces.

Para volver a crear los dibujos de los perros o las imágenes de este documento:

```powershell
uv run python -m darchenco.dibujos.generar
```

```powershell
uv run python docs/crear_imagenes.py
```

## Problemas frecuentes

| Pasa esto | Prueba esto |
|---|---|
| «Ahora no puedo pensar: comprueba que Ollama esté abierto» | Abre Ollama y comprueba con `ollama list` que el modelo elegido está instalado |
| No responde a su nombre | Mira que **Micrófono** esté marcado en el menú y que Windows use el micrófono correcto |
| Entiende mal las órdenes | Activa **Usar siempre el oído preciso** |
| La primera respuesta tarda | Es normal: el modelo se carga en la gráfica y se libera tras 5 minutos sin usarlo |
| No mueve la ventana de un programa | Los programas abiertos como administrador no lo permiten |
| Ya no se abre con Windows | Desmarca y vuelve a marcar **Iniciar con Windows** |

## Próximos pasos

- [x] Perrito, doce razas, menú y ajustes
- [x] Conversación por voz con modelos locales y en línea
- [x] Programas, ventanas, clima, temporizadores y recordatorios
- [ ] Dictado
- [ ] Buscar y abrir archivos y carpetas
- [ ] Permisos por niveles
- [ ] Noticias y resumen del día
- [ ] Juegos: pelota, trucos y huesos
- [ ] Instalador

## Autor

**Luis Gerardo Mancilla**, Ingeniero de Sistemas.

[Portafolio](https://luis3698.github.io/responsive-personal-portfolio/) · [GitHub](https://github.com/luis3698)

## Licencia

[MIT](LICENSE) © Luis Gerardo Mancilla
