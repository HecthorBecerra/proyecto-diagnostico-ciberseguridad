# 🔍 Sistema Miner-Visualizer — Análisis Estático de Código Fuente en GitHub

Sistema distribuido basado en **contenedores Docker** que clona repositorios populares de GitHub, extrae y tokeniza nombres de funciones/métodos del código fuente (Python y Java), y presenta un **ranking en tiempo real** de las palabras más frecuentes a través de un dashboard web interactivo.

---

## 📐 Arquitectura del Sistema

El sistema implementa un modelo **Productor-Consumidor** orquestado mediante **Docker Compose**:

| Componente | Rol | Descripción |
|---|---|---|
| **Miner** | Productor | Clona repositorios, analiza el código fuente y escribe los resultados de forma incremental en un archivo JSON compartido. |
| **Visualizer** | Consumidor | Sirve un dashboard web que lee el JSON generado por el Miner y renderiza un gráfico de barras actualizado automáticamente. |

### Comunicación entre componentes

La transmisión de datos **"en tiempo real"** se resuelve mediante dos mecanismos complementarios:

1. **Volumen Compartido de Docker** (`shared_data/`): Ambos contenedores montan el mismo directorio del host como volumen. El Miner escribe en `ranking.json` y el Visualizer lo lee, sin necesidad de una conexión de red entre servicios.

2. **Estrategia de Polling**: El frontend del Visualizer realiza peticiones HTTP al backend cada **2 segundos** (`setInterval`), que a su vez lee el archivo JSON actualizado. Esto permite observar cómo las barras del gráfico crecen progresivamente a medida que el Miner procesa cada archivo fuente.

```
┌──────────────┐     ranking.json     ┌──────────────────┐
│              │  ──── escribe ────▶   │                  │
│    Miner     │     (volumen         │   shared_data/   │
│  (Productor) │      compartido)     │                  │
│              │                      │                  │
└──────────────┘                      └────────┬─────────┘
                                               │
                                          lee cada 2s
                                               │
                                      ┌────────▼─────────┐
                                      │                  │
                                      │   Visualizer     │
                                      │  (Consumidor)    │
                                      │   :8000          │
                                      └──────────────────┘
```

---

## 🧠 Decisiones de Diseño y Supuestos

### 1. Análisis Sintáctico vs. Expresiones Regulares

Para la extracción de nombres de funciones/métodos se optó por **parsers sintácticos reales** en lugar de simples expresiones regulares:

- **Python → módulo `ast`**: Se utiliza el *Abstract Syntax Tree* nativo de Python para recorrer el árbol de nodos y extraer objetos `FunctionDef` y `AsyncFunctionDef`.
- **Java → biblioteca `javalang`**: Se emplea un parser completo que genera el AST del código Java y permite iterar sobre declaraciones de tipo `MethodDeclaration`.

**¿Por qué no Regex?** Una expresión regular como `def\s+(\w+)` podría capturar falsos positivos dentro de:
- **Comentarios multilínea** o docstrings que contengan la palabra `def`.
- **Cadenas de texto (strings)** que incluyan fragmentos de código como ejemplo.
- **Código comentado** que ya no forma parte del programa.

Los parsers sintácticos **garantizan** que solo se extraigan nombres de funciones y métodos que formen parte del **código ejecutable real**, proporcionando resultados fiables y precisos.

### 2. Persistencia Ligera con JSON Acumulativo

La comunicación entre el Miner y el Visualizer se realiza a través de un **archivo JSON plano** (`ranking.json`) en lugar de un *Message Broker* como Redis, RabbitMQ o Kafka.

**Justificación:**

- **Simplicidad**: No requiere infraestructura adicional — el JSON actúa simultáneamente como medio de comunicación y persistencia.
- **Bajo consumo de recursos**: Evita levantar servicios adicionales que incrementarían la memoria y CPU consumida por los contenedores.
- **Adecuado al volumen de datos**: El archivo almacena un diccionario `{palabra: conteo}` que rara vez supera unos pocos KB, haciendo innecesario un sistema de colas distribuido.
- **Escritura incremental**: El Miner actualiza el JSON tras procesar **cada archivo fuente** (no cada repositorio completo), permitiendo la visualización progresiva en tiempo real.

### 3. Clonación Superficial (`depth=1`)

Los repositorios se clonan utilizando `git clone --depth=1`, lo que descarga únicamente el **último commit** de la rama por defecto.

**Ventajas:**

- **Velocidad**: Reduce drásticamente el tiempo de descarga al omitir todo el historial de commits.
- **Ahorro de espacio en disco**: Un repositorio como `java-design-patterns` ocupa una fracción de su tamaño completo.
- **Suficiente para el análisis**: El análisis estático solo necesita el estado actual del código fuente, no su evolución histórica.

---

## 📁 Estructura del Proyecto

```
Ciberseguridad/
├── docker-compose.yml          # Orquestación de ambos servicios
│
├── miner/                      # 🔨 Componente Productor
│   ├── Dockerfile              # Imagen Docker del Miner
│   ├── requirements.txt        # Dependencias: javalang, GitPython
│   ├── main.py                 # Orquestador principal del Miner
│   ├── parsers.py              # Análisis sintáctico (ast + javalang)
│   ├── file_manager.py         # Clonación de repos y recorrido de archivos
│   └── storage.py              # Persistencia JSON acumulativa
│
├── visualizer/                 # 📊 Componente Consumidor
│   ├── Dockerfile              # Imagen Docker del Visualizer
│   ├── requirements.txt        # Dependencias: fastapi, uvicorn
│   ├── app.py                  # API REST (FastAPI) + servido de estáticos
│   └── static/
│       └── index.html          # Dashboard con gráfico Billboard.js
│
└── shared_data/                # 📂 Volumen compartido
    └── ranking.json            # Datos generados por el Miner, leídos por el Visualizer
```

---

## 🚀 Instrucciones de Ejecución

### Prerrequisitos

- [**Docker**](https://docs.docker.com/get-docker/) instalado y funcionando.
- [**Docker Compose**](https://docs.docker.com/compose/install/) disponible (incluido por defecto en Docker Desktop).

### Paso 1 — Clonar el repositorio

```bash
git clone <URL_DEL_REPOSITORIO>
cd Ciberseguridad
```

### Paso 2 — Construir y levantar los contenedores

```bash
docker-compose up --build
```

Este comando:
1. **Construye** las imágenes Docker de ambos servicios (`miner` y `visualizer`).
2. **Levanta** los contenedores.
3. El **Miner** comienza a clonar repositorios, analizar el código y escribir resultados en `shared_data/ranking.json`.
4. El **Visualizer** queda disponible de inmediato para servir el dashboard.

### Paso 3 — Ver el resultado gráfico

Abre tu navegador y visita:

```
http://localhost:8000
```

Verás un **gráfico de barras horizontal** que muestra las 10 palabras más frecuentes encontradas en el código fuente analizado. El gráfico se **actualiza automáticamente cada 2 segundos**, permitiendo observar en tiempo real cómo crecen las barras mientras el Miner procesa cada archivo.

### Detener los contenedores

```bash
docker-compose down
```

> **Nota:** Los resultados persisten en `shared_data/ranking.json` incluso tras detener los contenedores. Para un análisis limpio desde cero, elimina el archivo antes de volver a levantar el sistema:
> ```bash
> rm shared_data/ranking.json
> docker-compose up --build
> ```
