import bluetooth as ble_lib

class BluetoothManager:
    def __init__(self, nombre_dispositivo="ESP32-MPU6050", servicio_uuid="B0BE-BE11-015E-CC51C0C05E47"):
        self.ble = ble_lib.BLE()
        self.ble.active(True)
        self.conectado = False
        self.ultimo_recibido = None
        self._conn_handle = None
        self._central_irq = None

        UART_SERVICE = (ble_lib.UUID("6E400001-"+servicio_uuid),
                        ((ble_lib.UUID("6E400002-"+servicio_uuid), ble_lib.FLAG_WRITE,),
                         (ble_lib.UUID("6E400003-"+servicio_uuid), ble_lib.FLAG_NOTIFY,),),)
        ((self.rx_handle, self.tx_handle),) = self.ble.gatts_register_services((UART_SERVICE,))
        self.ble.irq(self._ble_callback)

        self._adv_payload = (b'\x02\x01\x06'
                             + bytes([len(nombre_dispositivo) + 1, 0x09])
                             + nombre_dispositivo.encode('utf-8'))
        self.ble.gap_advertise(100, self._adv_payload)

    def set_central_irq(self, handler):
        """Registra un handler para eventos BLE centrales (usado por BLECliente)."""
        self._central_irq = handler

    def pausar_publicidad(self):
        self.ble.gap_advertise(None)

    def reanudar_publicidad(self):
        self.ble.gap_advertise(100, self._adv_payload)

    def _ble_callback(self, event, data):
        if event == 1:   # PC conectada
            self._conn_handle = data[0]
            self.conectado = True
            print("Dispositivo conectado")
        elif event == 2: # PC desconectada
            self.conectado = False
            self._conn_handle = None
            self.ble.gap_advertise(100, self._adv_payload)
            print("Dispositivo desconectado")
        elif event == 3: # PC escribio algo
            valor = self.ble.gatts_read(self.rx_handle)
            self.ultimo_recibido = valor.decode('utf-8').strip()
        else:
            # Reenviar eventos centrales (scan, connect al carro, etc.) a BLECliente
            if self._central_irq:
                self._central_irq(event, data)

    def enviar_datos(self, mensaje):
        if self.conectado and self._conn_handle is not None:
            try:
                self.ble.gatts_notify(self._conn_handle, self.tx_handle, mensaje.encode())
            except OSError:
                pass

    def recibir_datos(self):
        dato = self.ultimo_recibido
        self.ultimo_recibido = None
        return dato
