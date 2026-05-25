import bluetooth as ble_manager

class BluetoothManager:
    def __init__(self, nombre_dispositivo="ESP32-MPU6050", servicio_uuid="B0BE-BE11-015E-CC51C0C05E47"):
        self.ble = ble_manager.BLE()
        self.ble.active(True)
        self.conectado = False
        self.ultimo_recibido = None
        self._adv_payload = b'\x02\x01\x06' + bytes([len(nombre_dispositivo) + 1, 0x09]) + nombre_dispositivo.encode('utf-8')

        # DEFINICION DEL SERVICIO TX/RX
        UART_SERVICE = (ble_manager.UUID("6E400001-"+servicio_uuid), ((ble_manager.UUID("6E400002-"+servicio_uuid), ble_manager.FLAG_WRITE,), (ble_manager.UUID("6E400003-"+servicio_uuid), ble_manager.FLAG_NOTIFY,)),)
        ((self.rx_handle, self.tx_handle),) = self.ble.gatts_register_services((UART_SERVICE,))
        self.ble.irq(self._ble_callback)
        self.ble.gap_advertise(100, self._adv_payload)

    def _ble_callback(self, event, data):
        if event == 1:  # CONNECT
            self.conectado = True
            #print("Dispositivo conectado")
        elif event == 2:  # DISCONNECT
            self.conectado = False
            #print("Dispositivo desconectado")
            self.ble.gap_advertise(100, self._adv_payload)
            self.ultimo_recibido = None
        elif event == 3:  # WRITE
            #conn_handle, attr_handle = data
            valor = self.ble.gatts_read(self.rx_handle)
            self.ultimo_recibido = valor.decode('utf-8').strip()
            return self.ultimo_recibido

    def enviar_datos(self, mensaje):
        if self.conectado:
            self.ble.gatts_notify(0, self.tx_handle, mensaje.encode())
            
    def recibir_datos(self):
        dato = self.ultimo_recibido
        self.ultimo_recibido = None
        return dato