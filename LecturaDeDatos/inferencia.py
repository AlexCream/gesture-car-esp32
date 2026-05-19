"""
Inferencia MLP en MicroPython — corre en el ESP32 de la mano.
Carga pesos desde pesos_modelo.bin (binario, eficiente en RAM).
No requiere TensorFlow ni ulab: usa struct y Python puro.
"""

import math
import struct

MAPA_COMANDOS = {
    "parar":              "P",
    "adelante":           "D",
    "atras":              "R",
    "adelante_izquierda": "DL",
    "adelante_derecha":   "DR",
    "atras_izquierda":    "RL",
    "atras_derecha":      "RR",
}

# Tamaños de cada capa: entrada → oculta1 → oculta2 → salida
_CAPAS = (6, 64, 32, 7)


def _relu(v):
    return [x if x > 0 else 0.0 for x in v]


def _softmax(v):
    m = max(v)
    e = [math.exp(x - m) for x in v]
    s = sum(e)
    return [x / s for x in e]


def _dense(x, raw, w_off, b_off, in_d, out_d):
    """Capa densa leyendo pesos directo del buffer binario (sin crear listas de floats)."""
    fmt_fila = f"{out_d}f"
    out = list(struct.unpack_from(fmt_fila, raw, b_off))  # bias
    for i in range(in_d):
        xi = x[i]
        fila = struct.unpack_from(fmt_fila, raw, w_off + i * out_d * 4)
        for j in range(out_d):
            out[j] += xi * fila[j]
    return out


class ModeloGestos:
    def __init__(self, archivo="pesos_modelo.bin"):
        with open(archivo, "rb") as f:
            raw = f.read()

        offset = 0

        # Leer labels
        n = raw[offset]; offset += 1
        labels = []
        for _ in range(n):
            largo = raw[offset]; offset += 1
            labels.append(raw[offset: offset + largo].decode()); offset += largo
        self._labels = labels

        # Scaler
        self._mean = struct.unpack_from("6f", raw, offset); offset += 24
        self._std  = struct.unpack_from("6f", raw, offset); offset += 24

        # Guardar offsets de cada capa (no desempacar todavia)
        in1, h1, h2, out = _CAPAS
        self._W1_off = offset;              offset += in1 * h1 * 4
        self._b1_off = offset;              offset += h1 * 4
        self._W2_off = offset;              offset += h1 * h2 * 4
        self._b2_off = offset;              offset += h2 * 4
        self._W3_off = offset;              offset += h2 * out * 4
        self._b3_off = offset

        self._raw = raw  # buffer binario en RAM (~11 KB)
        print("Modelo cargado:", self._labels)

    def predecir(self, valores):
        """
        valores: lista [ax, ay, az, gx, gy, gz]
        retorna: (comando, confianza)  ej: ("D", 0.94)
        """
        in1, h1, h2, out = _CAPAS

        # Normalizar
        x = [(valores[i] - self._mean[i]) / self._std[i] for i in range(6)]

        # Forward pass
        x = _relu(_dense(x, self._raw, self._W1_off, self._b1_off, in1, h1))
        x = _relu(_dense(x, self._raw, self._W2_off, self._b2_off, h1,  h2))
        x = _softmax(_dense(x, self._raw, self._W3_off, self._b3_off, h2, out))

        idx      = x.index(max(x))
        gesto    = self._labels[idx]
        comando  = MAPA_COMANDOS.get(gesto, "P")
        return comando, x[idx]
