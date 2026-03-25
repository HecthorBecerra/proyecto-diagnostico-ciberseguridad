"""
file_manager.py — Módulo para la descarga de repositorios y recorrido de archivos locales.

Proporciona funciones para clonar repositorios Git, recorrer
directorios filtrando archivos por extensión, y limpiar directorios
temporales de forma segura.
"""

import os
import shutil
import stat

import git


def clonar_repositorio(url: str, dir_destino: str) -> bool:
    """Clona un repositorio Git en el directorio de destino indicado.

    Si el directorio de destino ya existe, se elimina completamente
    antes de proceder con la clonación para garantizar una copia limpia.

    Args:
        url: URL del repositorio Git a clonar (HTTPS o SSH).
        dir_destino: Ruta local donde se clonará el repositorio.

    Returns:
        ``True`` si la clonación fue exitosa, ``False`` en caso de error.

    Examples:
        >>> clonar_repositorio("https://github.com/usuario/repo.git", "/tmp/repo")
        True
    """
    try:
        if os.path.exists(dir_destino):
            limpiar_directorio(dir_destino)

        git.Repo.clone_from(url, dir_destino, depth=1)
        return True
    except Exception:
        return False


def recorrer_y_filtrar_archivos(dir_raiz: str) -> dict[str, list[str]]:
    """Recorre recursivamente un directorio y clasifica archivos Python y Java.

    Utiliza ``os.walk`` para iterar sobre toda la estructura del directorio.
    Los directorios ocultos (aquellos cuyo nombre comienza con ``.``,
    como ``.git``) se excluyen del recorrido.

    Args:
        dir_raiz: Ruta absoluta del directorio raíz a recorrer.

    Returns:
        Diccionario con dos claves:

        - ``'python'``: lista de rutas absolutas de archivos ``.py``.
        - ``'java'``: lista de rutas absolutas de archivos ``.java``.

    Examples:
        >>> resultado = recorrer_y_filtrar_archivos("/tmp/repo")
        >>> print(resultado.keys())
        dict_keys(['python', 'java'])
    """
    archivos: dict[str, list[str]] = {
        "python": [],
        "java": [],
    }

    for directorio_actual, subdirectorios, nombres_archivos in os.walk(dir_raiz):
        # Filtrar directorios ocultos para que os.walk no descienda a ellos
        subdirectorios[:] = [
            d for d in subdirectorios if not d.startswith(".")
        ]

        for nombre_archivo in nombres_archivos:
            ruta_absoluta: str = os.path.join(directorio_actual, nombre_archivo)

            if nombre_archivo.endswith(".py"):
                archivos["python"].append(ruta_absoluta)
            elif nombre_archivo.endswith(".java"):
                archivos["java"].append(ruta_absoluta)

    return archivos


def _manejar_permisos_lectura(func, path, exc_info) -> None:  # noqa: ANN001
    """Callback para ``shutil.rmtree`` que maneja archivos de solo lectura.

    Los repositorios Git suelen contener archivos con permisos de solo
    lectura (especialmente dentro de ``.git/objects``).  Esta función
    añade permisos de escritura al archivo y reintenta la operación de
    eliminación.

    Args:
        func: Función que falló (por ejemplo ``os.unlink``).
        path: Ruta del archivo que causó el error.
        exc_info: Información de la excepción capturada.
    """
    os.chmod(path, stat.S_IWRITE)
    func(path)


def limpiar_directorio(dir_destino: str) -> None:
    """Elimina un directorio y todo su contenido de forma segura.

    Utiliza ``shutil.rmtree`` con un manejador de errores personalizado
    (:func:`_manejar_permisos_lectura`) que resuelve el problema típico de
    archivos de solo lectura presentes en repositorios Git clonados,
    tanto en Windows como en Linux.

    Args:
        dir_destino: Ruta absoluta del directorio a eliminar.

    Examples:
        >>> limpiar_directorio("/tmp/repo_clonado")
    """
    if os.path.exists(dir_destino):
        shutil.rmtree(dir_destino, onerror=_manejar_permisos_lectura)
