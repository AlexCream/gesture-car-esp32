"""
Script 3: Inferencia en tiempo real via BLE
- Se conecta al ESP32 maestro (mano) y recibe datos del sensor
- Clasifica el gesto con la neurona entrenada
- Envía el comando al ESP32 esclavo (carro)
"""

import asyncio
import pickle
import os
import numpy as np
from bleak import BleakScanner, BleakClient

NOMBRE_MAESTRO  = "ESP32-MPU6050"
NOMBRE_ESCLAVO  = "ESP32-AUTOMOVIL"
UUID_TX_MAESTRO = "6E400003-B0BE-BE11-015E-CC51C0C05E47"
UUID_RX_ESCLAVO = "6E400002-A1B5-C4F2-D5BA-1427B53AD843"
CONFIANZA_MINIMA = 0.80

CARPETA         = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_MODELO  = os.path.join(CARPETA, "..", "entrenamiento", "modelo_gestos.keras")
ARCHIVO_SCALER  = os.path.join(CARPETA, "..", "entrenamiento", "scaler.pkl")
ARCHIVO_ENCODER = os.path.join(CARPETA, "..", "entrenamiento", "encoder.pkl")

MAPA_COMANDOS = {
    "parar":              "P",
    "adelante":           "D",
    "atras":              "R",
    "adelante_izquierda": "DL",
    "adelante_derecha":   "DR",
    "atras_izquierda":    "RL",
    "atras_derecha":      "RR",
}

# --- Cargar modelo solo si existe ---
modelo = scaler = encoder = None
modelo_listo = False

if os.path.exists(ARCHIVO_MODELO) and os.path.exists(ARCHIVO_SCALER) and os.path.exists(ARCHIVO_ENCODER):
    import tensorflow as tf
    modelo  = tf.keras.models.load_model(ARCHIVO_MODELO)
    with open(ARCHIVO_SCALER, "rb") as f:
        scaler = pickle.load(f)
    with open(ARCHIVO_ENCODER, "rb") as f:
        encoder = pickle.load(f)
    modelo_listo = True
    print("Modelo cargado correctamente.")
else:
    print("Modelo no encontrado. Ejecuta primero 1_recolectar_datos.py y 2_entrenar_modelo.py")

cliente_esclavo: BleakClient = None
ultimo_comando  = None
recibiendo_datos = False


def parsear_datos(mensaje):
    try:
        partes = mensaje.split(", ")
        valores = [float(p.split(":")[1]) for p in partes]
        return valores if len(valores) == 6 else None
    except Exception:
        return None


async def enviar_comando(comando):
    global cliente_esclavo, ultimo_comando
    if cliente_esclavo and cliente_esclavo.is_connected and comando != ultimo_comando:
        await cliente_esclavo.write_gatt_char(UUID_RX_ESCLAVO, comando.encode())
        ultimo_comando = comando


def notificacion_maestro(sender, data):
    global recibiendo_datos
    recibiendo_datos = True
    if not modelo_listo:
        return

    mensaje = data.decode("utf-8", errors="ignore").strip()
    valores = parsear_datos(mensaje)
    if not valores:
        return

    X = scaler.transform(np.array([valores]))
    pred = modelo.predict(X, verbose=0)
    clase = np.argmax(pred)
    confianza = pred[0][clase]
    gesto = encoder.inverse_transform([clase])[0]

    if confianza >= CONFIANZA_MINIMA:
        comando = MAPA_COMANDOS.get(gesto, "P")
        print(f"Gesto: {gesto:20s}  Confianza: {confianza:.2f}  Comando: {comando}")
        asyncio.ensure_future(enviar_comando(comando))


async def main():
    global cliente_esclavo, recibiendo_datos

    while True:
        print("\nBuscando dispositivos BLE...")
        dispositivos = await BleakScanner.discover(timeout=5)
        nombres = {d.name: d for d in dispositivos}

        maestro_encontrado  = NOMBRE_MAESTRO in nombres
        esclavo_encontrado  = NOMBRE_ESCLAVO in nombres

        if not maestro_encontrado:
            print(f"  No se está recibiendo datos — '{NOMBRE_MAESTRO}' no encontrado")
        if not esclavo_encontrado:
            print(f"  No se está recibiendo datos — '{NOMBRE_ESCLAVO}' no encontrado")

        if not maestro_encontrado or not esclavo_encontrado:
            await asyncio.sleep(3)
            continue

        try:
            async with BleakClient(nombres[NOMBRE_ESCLAVO]) as esclavo:
                cliente_esclavo = esclavo
                print(f"Conectado al esclavo: {NOMBRE_ESCLAVO}")

                async with BleakClient(nombres[NOMBRE_MAESTRO]) as maestro:
                    print(f"Conectado al maestro: {NOMBRE_MAESTRO}")
                    if not modelo_listo:
                        print("Esperando modelo... ejecuta 2_entrenar_modelo.py primero\n")
                    else:
                        print("Sistema activo. Ctrl+C para detener.\n")

                    await maestro.start_notify(UUID_TX_MAESTRO, notificacion_maestro)

                    while True:
                        await asyncio.sleep(2)
                        if not recibiendo_datos:
                            print("No se está recibiendo datos del maestro...")
                        recibiendo_datos = False

        except KeyboardInterrupt:
            print("\nDetenido.")
            await enviar_comando("P")
            break
        except Exception as e:
            print(f"Conexión perdida: {e}. Reintentando...")
            await asyncio.sleep(3)


if __name__ == "__main__":
    asyncio.run(main())
