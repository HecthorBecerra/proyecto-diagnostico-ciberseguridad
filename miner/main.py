"""
main.py — Orquestador principal del Miner de análisis estático de código.

Une los módulos ``parsers``, ``file_manager`` y ``storage`` para:
1. Clonar repositorios populares de GitHub.
2. Recorrer y filtrar archivos Python / Java.
3. Extraer y tokenizar nombres de funciones/métodos.
4. Persistir el conteo acumulativo de palabras en un archivo JSON.
"""

import logging
import os

from file_manager import clonar_repositorio, limpiar_directorio, recorrer_y_filtrar_archivos
from parsers import parsear_java, parsear_python
from storage import actualizar_conteo_global

# ──────────────────────────────────────────────
# Configuración de logging
# ──────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger: logging.Logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# Constantes
# ──────────────────────────────────────────────
TEMP_DIR: str = "./temp_repos"
JSON_PATH: str = "./shared_data/ranking.json"

REPOSITORIOS: list[str] = [
    "https://github.com/public-apis/public-apis.git",           #APIs públicas
    "https://github.com/donnemartin/system-design-primer.git",  #Diseño de sistemas
    "https://github.com/vinta/awesome-python.git",              #Recursos Python
    "https://github.com/TheAlgorithms/Python.git",              #Algoritmos en Python
    "https://github.com/langchain-ai/langchain.git",            #LLM framework
    "https://github.com/Snailclimb/JavaGuide.git",              #Guía Java
    "https://github.com/krahets/hello-algo.git",                #Algoritmos animados
    "https://github.com/iluwatar/java-design-patterns.git",     #Patrones de diseño
    "https://github.com/macrozheng/mall.git",                   #E-commerce Spring Boot
    "https://github.com/doocs/advanced-java.git",               #Patrones de diseño (Java)
]


def obtener_nombre_repo(url: str) -> str:
    """Extrae el nombre del repositorio a partir de su URL.

    Args:
        url: URL del repositorio (ej. ``"https://github.com/user/repo.git"``).

    Returns:
        Nombre del repositorio sin la extensión ``.git``.
    """
    return url.rstrip("/").split("/")[-1].replace(".git", "")


def leer_archivo(ruta: str) -> str:
    """Lee el contenido de un archivo como texto UTF-8.

    Si el archivo contiene bytes que no pueden decodificarse como UTF-8,
    se ignoran los caracteres problemáticos.

    Args:
        ruta: Ruta absoluta al archivo.

    Returns:
        Contenido del archivo como string, o string vacío en caso de error.
    """
    try:
        with open(ruta, "r", encoding="utf-8", errors="ignore") as archivo:
            return archivo.read()
    except (IOError, OSError) as e:
        logger.warning("No se pudo leer '%s': %s", ruta, e)
        return ""


def procesar_repositorio(url: str) -> None:
    """Procesa un único repositorio: clona, analiza y actualiza el conteo global.

    Args:
        url: URL del repositorio Git a procesar.
    """
    nombre_repo: str = obtener_nombre_repo(url)
    dir_destino: str = os.path.join(TEMP_DIR, nombre_repo)

    # ── Paso 1: Clonar ──
    logger.info("Clonando repositorio '%s' ...", nombre_repo)
    exito: bool = clonar_repositorio(url, dir_destino)

    if not exito:
        logger.error("Falló la clonación de '%s'. Saltando.", nombre_repo)
        return

    logger.info("Repositorio '%s' clonado exitosamente.", nombre_repo)

    # ── Paso 2: Recorrer y filtrar archivos ──
    logger.info("Buscando archivos .py y .java en '%s' ...", nombre_repo)
    archivos: dict[str, list[str]] = recorrer_y_filtrar_archivos(dir_destino)

    total_py: int = len(archivos["python"])
    total_java: int = len(archivos["java"])
    logger.info(
        "Encontrados %d archivos Python y %d archivos Java.",
        total_py,
        total_java,
    )

    total_palabras: int = 0

    # ── Paso 3: Procesar archivos Python (escritura incremental) ──
    if total_py > 0:
        logger.info("Procesando %d archivos Python ...", total_py)
        for i, ruta in enumerate(archivos["python"], start=1):
            contenido: str = leer_archivo(ruta)
            if contenido:
                palabras: list[str] = parsear_python(contenido)
                if palabras:
                    actualizar_conteo_global(JSON_PATH, palabras)
                    total_palabras += len(palabras)
                    logger.info(
                        "  [Python %d/%d] +%d palabras → %s",
                        i, total_py, len(palabras), os.path.basename(ruta),
                    )

    # ── Paso 4: Procesar archivos Java (escritura incremental) ──
    if total_java > 0:
        logger.info("Procesando %d archivos Java ...", total_java)
        for i, ruta in enumerate(archivos["java"], start=1):
            contenido = leer_archivo(ruta)
            if contenido:
                palabras = parsear_java(contenido)
                if palabras:
                    actualizar_conteo_global(JSON_PATH, palabras)
                    total_palabras += len(palabras)
                    if i % 50 == 0 or i == total_java:
                        logger.info(
                            "  [Java %d/%d] %d palabras acumuladas ...",
                            i, total_java, total_palabras,
                        )

    logger.info(
        "Total: %d palabras extraídas de '%s'.", total_palabras, nombre_repo,
    )

    # ── Paso 5: Limpiar repositorio clonado ──
    logger.info("Limpiando directorio temporal de '%s' ...", nombre_repo)
    limpiar_directorio(dir_destino)

    logger.info("Repositorio '%s' finalizado.\n", nombre_repo)


def main() -> None:
    """Punto de entrada principal del Miner.

    Crea los directorios necesarios, itera sobre la lista de repositorios
    y procesa cada uno secuencialmente.
    """
    logger.info("=" * 60)
    logger.info("MINER DE ANÁLISIS ESTÁTICO — INICIO")
    logger.info("=" * 60)

    # Crear directorios necesarios
    os.makedirs(TEMP_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(JSON_PATH), exist_ok=True)

    total_repos: int = len(REPOSITORIOS)

    for indice, url in enumerate(REPOSITORIOS, start=1):
        logger.info(
            "── Repositorio %d/%d ──────────────────────────",
            indice,
            total_repos,
        )
        procesar_repositorio(url)

    logger.info("=" * 60)
    logger.info("MINER FINALIZADO. Resultados en: %s", JSON_PATH)
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
