"""
parsers.py — Módulo principal de análisis estático de código para el Miner.

Proporciona funciones para parsear código fuente Python y Java,
extraer nombres de funciones/métodos y tokenizarlos en palabras
semánticas individuales.
"""

import ast
import re

import javalang


def limpiar_y_tokenizar_nombre(nombre: str) -> list[str]:
    """Recibe el nombre bruto de un método o función y lo separa en palabras individuales.

    Soporta tanto **camelCase** / **PascalCase** como **snake_case**.

    Algoritmo:
        1. Inserta un separador ``_`` entre transiciones minúscula→mayúscula
           y entre secuencias de mayúsculas seguidas de minúsculas (ej. ``XMLParser`` → ``XML_Parser``).
        2. Divide el resultado por ``_``.
        3. Convierte cada fragmento a minúsculas.
        4. Descarta números sueltos y cadenas vacías.

    Args:
        nombre: Nombre bruto del identificador (ej. ``"calcularTotal"``, ``"get_user_data"``).

    Returns:
        Lista de palabras válidas en minúsculas.

    Examples:
        >>> limpiar_y_tokenizar_nombre("calcularTotal")
        ['calcular', 'total']
        >>> limpiar_y_tokenizar_nombre("get_user_data")
        ['get', 'user', 'data']
        >>> limpiar_y_tokenizar_nombre("XMLParser")
        ['xml', 'parser']
    """
    # Insertar '_' en transiciones minúscula→mayúscula  (ej. calcularTotal → calcular_Total)
    nombre = re.sub(r"([a-z])([A-Z])", r"\1_\2", nombre)
    # Insertar '_' entre secuencia de mayúsculas y una mayúscula+minúscula (ej. XMLParser → XML_Parser)
    nombre = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", nombre)

    partes: list[str] = nombre.split("_")

    palabras: list[str] = [
        parte.lower()
        for parte in partes
        if parte and not parte.isdigit()
    ]

    return palabras


def parsear_python(codigo_fuente: str) -> list[str]:
    """Parsea código fuente Python y extrae las palabras semánticas de cada función definida.

    Utiliza la librería nativa ``ast`` para generar el árbol sintáctico abstracto
    del código fuente proporcionado.  Recorre **todos** los nodos del árbol y
    recolecta los nombres de las definiciones de funciones (``FunctionDef``) y
    funciones asíncronas (``AsyncFunctionDef``).

    Cada nombre encontrado se procesa con :func:`limpiar_y_tokenizar_nombre`
    para obtener las palabras individuales.

    Args:
        codigo_fuente: Texto completo de un archivo ``.py``.

    Returns:
        Lista plana de palabras limpias extraídas de los nombres de funciones.
        Retorna una lista vacía si el código contiene errores de sintaxis.

    Examples:
        >>> codigo = '''
        ... def calcular_total(items):
        ...     pass
        ...
        ... async def obtenerDatos():
        ...     pass
        ... '''
        >>> parsear_python(codigo)
        ['calcular', 'total', 'obtener', 'datos']
    """
    try:
        arbol: ast.Module = ast.parse(codigo_fuente)
    except SyntaxError:
        return []

    palabras: list[str] = []

    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            palabras.extend(limpiar_y_tokenizar_nombre(nodo.name))

    return palabras


def parsear_java(codigo_fuente: str) -> list[str]:
    """Parsea código fuente Java y extrae las palabras semánticas de cada método declarado.

    Utiliza la librería externa ``javalang`` para generar el árbol sintáctico
    del código fuente proporcionado.  Itera sobre el árbol filtrando los nodos
    de tipo ``MethodDeclaration`` y recolecta sus nombres.

    Cada nombre encontrado se procesa con :func:`limpiar_y_tokenizar_nombre`
    para obtener las palabras individuales.

    Args:
        codigo_fuente: Texto completo de un archivo ``.java``.

    Returns:
        Lista plana de palabras limpias extraídas de los nombres de métodos.
        Retorna una lista vacía si el código contiene errores de parseo.

    Examples:
        >>> codigo = '''
        ... public class MiClase {
        ...     public void calcularTotal() {}
        ...     private String getUserData() {}
        ... }
        ... '''
        >>> parsear_java(codigo)
        ['calcular', 'total', 'get', 'user', 'data']
    """
    try:
        arbol: javalang.tree.CompilationUnit = javalang.parse.parse(codigo_fuente)
    except javalang.parser.JavaSyntaxError:
        return []
    except javalang.tokenizer.LexerError:
        return []

    palabras: list[str] = []

    for _, nodo in arbol.filter(javalang.tree.MethodDeclaration):
        palabras.extend(limpiar_y_tokenizar_nombre(nodo.name))

    return palabras
