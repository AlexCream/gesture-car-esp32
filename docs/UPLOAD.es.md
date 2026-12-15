windows:
mpremote connect COM8 fs cp ble_manager.py :ble_manager.py
mpremote connect COM8 fs cp sensor.py :sensor.py
mpremote connect COM8 fs cp main.py :main.py

Linux
./.venv/bin/mpremote connect /dev/ttyUSB0 fs cp LecturaDeDatos/ble_manager.py :ble_manager.py