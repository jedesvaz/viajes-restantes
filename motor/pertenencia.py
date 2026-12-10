"""Funciones de pertenencia difusa implementadas con NumPy.

Se implementan a mano (sin scikit-fuzzy) para tener control total del
cálculo, evitar dependencias pesadas en el despliegue y poder explicar
cada línea frente al jurado.
"""

import numpy as np


def trapecio(x, a, b, c, d):
    """Función de pertenencia trapezoidal.

    Sube de 0 a 1 entre a y b, se mantiene en 1 entre b y c, y baja a 0
    entre c y d. Si a == b (o c == d), el lado correspondiente es vertical:
    así se representan los "hombros" en los extremos del universo.

    Acepta un número o un arreglo de NumPy y regresa lo mismo.
    """
    x = np.asarray(x, dtype=float)

    if a == b:
        subida = np.where(x >= a, 1.0, 0.0)
    else:
        subida = (x - a) / (b - a)

    if c == d:
        bajada = np.where(x <= d, 1.0, 0.0)
    else:
        bajada = (d - x) / (d - c)

    grado = np.minimum(np.minimum(subida, 1.0), bajada)
    return np.clip(grado, 0.0, 1.0)


def triangulo(x, a, b, c):
    """Función de pertenencia triangular: un trapecio con la meseta en un punto."""
    return trapecio(x, a, b, b, c)