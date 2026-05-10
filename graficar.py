import serial
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque

# Conectar al ESP32
ser = serial.Serial('COM8', 115200, timeout=1)

# Buffers para los datos (últimos 200 puntos)
max_puntos = 200
ax_data = deque(maxlen=max_puntos)
ay_data = deque(maxlen=max_puntos)
az_data = deque(maxlen=max_puntos)
gx_data = deque(maxlen=max_puntos)
gy_data = deque(maxlen=max_puntos)
gz_data = deque(maxlen=max_puntos)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6))
fig.suptitle('MPU-6050 en tiempo real')

def actualizar(frame):
    while ser.in_waiting:
        try:
            linea = ser.readline().decode('utf-8').strip()
            valores = linea.split(',')
            if len(valores) == 6:
                ax_data.append(float(valores[0]))
                ay_data.append(float(valores[1]))
                az_data.append(float(valores[2]))
                gx_data.append(float(valores[3]))
                gy_data.append(float(valores[4]))
                gz_data.append(float(valores[5]))
        except:
            pass

    ax1.clear()
    ax1.plot(ax_data, label='X', color='red')
    ax1.plot(ay_data, label='Y', color='green')
    ax1.plot(az_data, label='Z', color='blue')
    ax1.set_ylabel('Aceleración (g)')
    ax1.set_ylim(-3, 3)
    ax1.legend(loc='upper right')
    ax1.grid(True)

    ax2.clear()
    ax2.plot(gx_data, label='X', color='red')
    ax2.plot(gy_data, label='Y', color='green')
    ax2.plot(gz_data, label='Z', color='blue')
    ax2.set_ylabel('Giroscopio (°/s)')
    ax2.set_ylim(-300, 300)
    ax2.legend(loc='upper right')
    ax2.grid(True)

ani = animation.FuncAnimation(fig, actualizar, interval=50)
plt.tight_layout()
plt.show()
ser.close()