# Compilador Mínimo: Pipeline con Tabla de Símbolos, ETDS y Código de 3 Direcciones

## Descripción
Este proyecto implementa un compilador mínimo para un lenguaje de programación simple (subconjunto inspirado en C/Java). El pipeline incluye:
- **Léxico (Lexer)**: Tokenización del código fuente.
- **Sintáctico (Parser)**: Análisis recursivo descendente para construir el Árbol de Sintaxis Abstracta (AST).
- **Tabla de Símbolos**: Gestión de variables con ámbitos, tipos (int, float, bool) y estado de inicialización.
- **ETDS (Esquema de Traducción Dirigida por Sintaxis)**: Reglas textuales para traducción durante el parsing.
- **Generador de Código de 3 Direcciones**: Decora el AST con tipos y direcciones, generando código intermedio.
- **Visualizaciones**: AST decorado en PNG, tabla de símbolos en CSV/PNG, código 3D en TXT/PNG.

## Requisitos
- Python 3.x
- Bibliotecas: `matplotlib`, `csv`

Instalación de dependencias:
```
pip install matplotlib
```

- **Entrada**: Archivo `.txt` con código en el lenguaje simple (e.g., ejemplos en la sección inferior).
- **Salida**: Carpeta `out_<nombre_entrada>` con:
  - `AST_decorado.png`: Árbol AST con tipos y direcciones.
  - `tabla_simbolos.csv`: Tabla de símbolos en CSV (identificador, tipo, inicializado, nivel de ámbito).
  - `tabla_simbolos.png`: Imagen de la tabla.
  - `ETDS.txt`: Reglas ETDS textuales.
  - `codigo_3dir.txt`: Código de 3 direcciones generado.
  - `codigo_3dir.png`: Imagen del código 3D.

Ejemplo de ejecución:
```
python simbolos.py ejemplo.txt
```
Genera `out_ejemplo/` con los archivos.
