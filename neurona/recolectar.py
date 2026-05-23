"""
Recolectar datos de entrenamiento — CarroListo
Conecta al ESP32 maestro (mano) via BLE y graba gestos etiquetados en CSV.
Labels: p, d, dl, dr, r, rl, rr  (compatibles con 2_entrenar_modelo.py)
"""

import asyncio
import csv
import os
from bleak import BleakScanner, BleakClient

NOMBRE_MAESTRO     = "ESP32-MPU6050"
UUID_TX            = "6E400003-B0BE-BE11-015E-CC51C0C05E47"
CARPETA            = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_CSV        = os.path.join(CARPETA, "datos_gestos.csv")
MUESTRAS_POR_GESTO = 300

# Codigo corto que escribe el usuario → nombre largo que se guarda en el CSV
# Los nombres largos deben coincidir exactamente con MAPA_COMANDOS de 3_inferencia.py
LABELS = {
    "p":  ("parar",              "Parar            (mano horizontal, neutra)"),
    "d":  ("adelante",           "Adelante         (inclinar mano hacia adelante)"),
    "dl": ("adelante_izquierda", "Adelante izq     (adelante + inclinacion izquierda)"),
    "dr": ("adelante_derecha",   "Adelante der     (adelante + inclinacion derecha)"),
    "r":  ("atras",              "Atras            (inclinar mano hacia atras)"),
    "rl": ("atras_izquierda",    "Atras izq        (atras + inclinacion izquierda)"),
    "rr": ("atras_derecha",      "Atras der        (atras + inclinacion derecha)"),
}

# Estado compartido entre la corrutina BLE y la de captura
ultimo_dato:    list  = None
muestras_buf:   list  = []
grabando:       bool  = False
label_actual:   str   = ""
totales:        dict  = {k: 0 for k in LABELS}


# ── Logica de deteccion por umbrales ───────────────────────────────────────

def inferir_posicion(ax: float, ay: float, az: float) -> str:
    """
    Detecta la posicion por umbrales para guiar visualmente al usuario.
    No se usa para entrenar — solo como indicador de que el gesto es correcto.

    Ejes segun README:
      ay positivo  = inclinar mano hacia adelante
      ay negativo  = inclinar mano hacia atras
      ax positivo  = inclinar hacia la izquierda
      ax negativo  = inclinar hacia la derecha
    """
    TILT = 0.30   # umbral para adelante/atras
    LADO = 0.25   # umbral para izquierda/derecha

    fw = ay < -TILT
    bk = ay >  TILT
    lf = ax >  LADO
    rt = ax < -LADO

    if fw and lf: return "dl"
    if fw and rt: return "dr"
    if fw:        return "d"
    if bk and lf: return "rl"
    if bk and rt: return "rr"
    if bk:        return "r"
    return "p"


# ── Callback BLE ───────────────────────────────────────────────────────────

def parsear_datos(mensaje: str):
    try:
        partes  = mensaje.split(", ")
        valores = [float(p.split(":")[1]) for p in partes]
        return valores if len(valores) == 6 else None
    except Exception:
        return None


def notificacion(sender, data):
    global ultimo_dato, muestras_buf, grabando, label_actual
    valores = parsear_datos(data.decode("utf-8", errors="ignore").strip())
    if not valores:
        return
    ultimo_dato = valores
    if grabando and len(muestras_buf) < MUESTRAS_POR_GESTO:
        muestras_buf.append(valores + [label_actual])


# ── UI de captura ──────────────────────────────────────────────────────────

def _barra(valor: float, ancho: int = 10) -> str:
    filled = min(ancho, int(abs(valor) * ancho))
    lado   = "→" if valor < 0 else "←" if valor > 0 else " "
    return lado + "█" * filled + "░" * (ancho - filled)


def mostrar_estado():
    if not ultimo_dato:
        print("  [sensor] esperando datos...")
        return
    ax, ay, az, gx, gy, gz = ultimo_dato
    sugerido = inferir_posicion(ax, ay, az)
    print(f"  Sensor : AX:{ax:+.2f}  AY:{ay:+.2f}  AZ:{az:+.2f} | "
          f"GX:{gx:+6.1f}  GY:{gy:+6.1f}  GZ:{gz:+6.1f}")
    _, desc_sugerido = LABELS[sugerido]
    print(f"  Detecta: [{sugerido.upper():2s}]  {desc_sugerido}")


def mostrar_menu():
    print()
    print("  LABELS DISPONIBLES:")
    for k, (nombre, desc) in LABELS.items():
        n = totales[k]
        barra = "▓" * (n // 100)
        print(f"    {k:2s}  →  {desc:<45s}  {n:4d} muestras  {barra}")
    print("    q   →  Guardar y salir")


async def capturar_loop(writer, f):
    global muestras_buf, grabando, label_actual, totales
    loop = asyncio.get_event_loop()

    while True:
        await asyncio.sleep(0.4)   # pausa para tener datos frescos del sensor

        print("\n" + "═" * 65)
        mostrar_estado()
        mostrar_menu()
        print("═" * 65)

        opcion = await loop.run_in_executor(
            None, lambda: input("\n  Elige label: ").strip().lower()
        )

        if opcion == "q":
            break
        if opcion not in LABELS:
            print("  Opcion no valida. Usa: p d dl dr r rl rr")
            continue

        nombre_largo, desc_opcion = LABELS[opcion]
        label_actual = nombre_largo          # guarda "adelante", "pare", etc. en el CSV
        print(f"\n  Gesto: {desc_opcion}")
        print("  Manten la posicion y espera...")

        for n in [3, 2, 1]:
            print(f"  {n}...", end="", flush=True)
            await asyncio.sleep(1)
        print(" ¡AHORA!")
        await asyncio.sleep(0.15)

        muestras_buf = []
        grabando     = True

        while len(muestras_buf) < MUESTRAS_POR_GESTO:
            pct = int(len(muestras_buf) / MUESTRAS_POR_GESTO * 30)
            bar = "█" * pct + "░" * (30 - pct)
            print(f"\r  [{bar}] {len(muestras_buf):3d}/{MUESTRAS_POR_GESTO}", end="", flush=True)
            await asyncio.sleep(0.05)

        grabando = False
        writer.writerows(muestras_buf)
        f.flush()
        totales[opcion] += MUESTRAS_POR_GESTO
        print(f"\r  [{'█' * 30}] {MUESTRAS_POR_GESTO}/{MUESTRAS_POR_GESTO}  ✓ guardado\n")


# ── Main ───────────────────────────────────────────────────────────────────

async def main():
    print(f"\nBuscando '{NOMBRE_MAESTRO}'...")
    dispositivo = await BleakScanner.find_device_by_name(NOMBRE_MAESTRO, timeout=10)
    if not dispositivo:
        print(f"  No se encontro '{NOMBRE_MAESTRO}'. Verifica que el ESP32 este encendido.")
        return

    archivo_nuevo = not os.path.exists(ARCHIVO_CSV)

    async with BleakClient(dispositivo) as cliente:
        print(f"  Conectado a {NOMBRE_MAESTRO}")
        await cliente.start_notify(UUID_TX, notificacion)

        with open(ARCHIVO_CSV, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if archivo_nuevo:
                writer.writerow(["ax", "ay", "az", "gx", "gy", "gz", "gesto"])
            await capturar_loop(writer, f)

        await cliente.stop_notify(UUID_TX)

    total = sum(totales.values())
    print(f"\n  Total recolectado esta sesion: {total} muestras")
    print(f"  CSV: {ARCHIVO_CSV}\n")


if __name__ == "__main__":
    asyncio.run(main())
