"""
Script 2: Entrenar la neurona artificial con Keras
Lee datos_gestos.csv y entrena una red neuronal para clasificar los 7 gestos.
Guarda el modelo, el escalador y el encoder para usarlos en inferencia.
"""

import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
import tensorflow as tf
from tensorflow import keras

import os
CARPETA = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_CSV     = os.path.join(CARPETA, "..", "recoleccion", "pc", "datos_gestos.csv")
ARCHIVO_MODELO  = os.path.join(CARPETA, "modelo_gestos.keras")
ARCHIVO_SCALER  = os.path.join(CARPETA, "scaler.pkl")
ARCHIVO_ENCODER = os.path.join(CARPETA, "encoder.pkl")

# --- Cargar datos ---
df = pd.read_csv(ARCHIVO_CSV)
print(f"Total de muestras: {len(df)}")
print(f"Distribución:\n{df['gesto'].value_counts()}\n")

X = df[["ax", "ay", "az"]].values
y = df["gesto"].values

# --- Codificar etiquetas y escalar ---
encoder = LabelEncoder()
y_enc = encoder.fit_transform(y)
num_clases = len(encoder.classes_)
print(f"Clases: {list(encoder.classes_)}")

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y_enc, test_size=0.2, random_state=42, stratify=y_enc
)

# --- Modelo ---
modelo = keras.Sequential([
    keras.layers.Input(shape=(3,)),
    keras.layers.Dense(64, activation="relu"),
    keras.layers.Dropout(0.3),
    keras.layers.Dense(32, activation="relu"),
    keras.layers.Dropout(0.2),
    keras.layers.Dense(num_clases, activation="softmax"),
])

modelo.compile(
    optimizer="adam",
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)

modelo.summary()

# --- Entrenar ---
print("\nEntrenando...")
modelo.fit(
    X_train, y_train,
    epochs=100,
    batch_size=32,
    validation_data=(X_test, y_test),
    verbose=1,
)

loss, accuracy = modelo.evaluate(X_test, y_test, verbose=0)
print(f"\nPrecisión en test: {accuracy * 100:.2f}%")

# --- Guardar ---
modelo.save(ARCHIVO_MODELO)
with open(ARCHIVO_SCALER, "wb") as f:
    pickle.dump(scaler, f)
with open(ARCHIVO_ENCODER, "wb") as f:
    pickle.dump(encoder, f)

print(f"\nModelo  → {ARCHIVO_MODELO}")
print(f"Scaler  → {ARCHIVO_SCALER}")
print(f"Encoder → {ARCHIVO_ENCODER}")
