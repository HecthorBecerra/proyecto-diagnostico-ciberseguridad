"""
storage.py — Módulo de persistencia de datos mediante archivo JSON acumulativo.

Proporciona funciones para actualizar y mantener un conteo global
de palabras extraídas del análisis estático de código, almacenado
en un archivo JSON.
"""

import json
import logging
from collections import Counter

logger: logging.Logger = logging.getLogger(__name__)


def actualizar_conteo_global(ruta_json: str, nuevas_palabras: list[str]) -> None:
    """Actualiza el conteo acumulativo de palabras en un archivo JSON.

    Lee el archivo JSON existente (si existe), carga su contenido en un
    ``Counter``, lo fusiona con las nuevas palabras proporcionadas y
    guarda el resultado de vuelta en el mismo archivo.

    Si el archivo no existe o está vacío, se parte de un diccionario vacío.

    Args:
        ruta_json: Ruta al archivo ``ranking.json`` donde se persiste el conteo.
        nuevas_palabras: Lista de palabras extraídas del análisis estático
            que se sumarán al conteo existente.

    Raises:
        IOError: Si ocurre un error de lectura/escritura no recuperable
            (se captura internamente y se registra mediante logging).

    Examples:
        >>> actualizar_conteo_global("ranking.json", ["calcular", "total", "calcular"])
        # ranking.json → {"calcular": 2, "total": 1}

        >>> actualizar_conteo_global("ranking.json", ["calcular", "dato"])
        # ranking.json → {"calcular": 3, "total": 1, "dato": 1}
    """
    conteo_existente: Counter[str] = Counter()

    # --- Lectura del archivo existente ---
    try:
        with open(ruta_json, "r", encoding="utf-8") as archivo:
            contenido: str = archivo.read()
            if contenido.strip():
                datos: dict[str, int] = json.loads(contenido)
                conteo_existente = Counter(datos)
    except FileNotFoundError:
        # Primera ejecución: el archivo aún no existe
        pass
    except json.JSONDecodeError:
        logger.warning("El archivo '%s' contiene JSON inválido. Se reiniciará el conteo.", ruta_json)
    except IOError as e:
        logger.error("No se pudo leer '%s': %s", ruta_json, e)
        return

    # --- Fusión de conteos ---
    conteo_nuevas: Counter[str] = Counter(nuevas_palabras)
    conteo_total: Counter[str] = conteo_existente + conteo_nuevas

    # --- Escritura del resultado ---
    try:
        with open(ruta_json, "w", encoding="utf-8") as archivo:
            json.dump(dict(conteo_total), archivo, indent=4, ensure_ascii=False)
    except IOError as e:
        logger.error("No se pudo escribir en '%s': %s", ruta_json, e)
