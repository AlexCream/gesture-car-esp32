"""
Exporta los pesos del modelo a formato binario para MicroPython.
El formato binario usa 4 bytes por float en vez de ~20 bytes en Python,
lo que permite cargar el modelo en el ESP32 sin MemoryError.

Genera: sistema_completo/esp32_sensor/pesos_modelo.bin  (subir al ESP32 de la mano)
"""

import os
import pickle
import struct
import numpy as np
import tensorflow as tf

CARPETA        = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_MODELO  = os.path.join(CARPETA, "modelo_gestos.keras")
ARCHIVO_SCALER  = os.path.join(CARPETA, "scaler.pkl")
ARCHIVO_ENCODER = os.path.join(CARPETA, "encoder.pkl")
DESTINO         = os.path.join(CARPETA, "..", "sistema_completo", "esp32_sensor", "pesos_modelo.bin")

# ── Cargar modelo ──────────────────────────────────────────────────────────

modelo  = tf.keras.models.load_model(ARCHIVO_MODELO)
with open(ARCHIVO_SCALER, "rb") as f:
    scaler = pickle.load(f)
with open(ARCHIVO_ENCODER, "rb") as f:
    encoder = pickle.load(f)

capas = [l for l in modelo.layers if l.get_weights()]
assert len(capas) == 3, f"Se esperaban 3 capas Dense, hay {len(capas)}"

W1, b1 = capas[0].get_weights()   # (6,  64) y (64,)
W2, b2 = capas[1].get_weights()   # (64, 32) y (32,)
W3, b3 = capas[2].get_weights()   # (32,  7) y  (7,)

mean   = scaler.mean_.astype(np.float32)
std    = scaler.scale_.astype(np.float32)
labels = encoder.classes_.tolist()

print(f"Capas: {W1.shape} → {W2.shape} → {W3.shape}")
print(f"Clases: {labels}")

# ── Escribir binario ───────────────────────────────────────────────────────
# Formato:
#   1 byte  : numero de labels
#   por cada label: 1 byte longitud + N bytes string
#   6 float32 : scaler mean
#   6 float32 : scaler std
#   W1 (6*64  float32, row-major)  + b1 (64  float32)
#   W2 (64*32 float32, row-major)  + b2 (32  float32)
#   W3 (32*7  float32, row-major)  + b3 (7   float32)

with open(DESTINO, "wb") as f:
    # Labels
    f.write(struct.pack("B", len(labels)))
    for label in labels:
        enc = label.encode("utf-8")
        f.write(struct.pack("B", len(enc)))
        f.write(enc)

    # Scaler
    f.write(mean.tobytes())
    f.write(std.tobytes())

    # Pesos (Keras almacena como float32 o float64, forzar float32)
    f.write(W1.astype(np.float32).tobytes())
    f.write(b1.astype(np.float32).tobytes())
    f.write(W2.astype(np.float32).tobytes())
    f.write(b2.astype(np.float32).tobytes())
    f.write(W3.astype(np.float32).tobytes())
    f.write(b3.astype(np.float32).tobytes())

size = os.path.getsize(DESTINO)
print(f"\nArchivo binario: {os.path.abspath(DESTINO)}")
print(f"Tamaño: {size} bytes ({size//1024} KB)")
print("Sube pesos_modelo.bin al ESP32 con mpremote.")
