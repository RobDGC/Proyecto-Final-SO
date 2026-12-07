# Proyecto Final - Sistemas Operativos

Servicio TCP en Python ejecutado con systemd en **Ubuntu Server 26.04 LTS**, con límites de recursos y configuración de seguridad (defensa en profundidad). Incluye además un paquete `.deb` de ejemplo.

**Curso:** Sistemas Operativos (ICC-331), PUCMM
**Autores:** Robert Daniel García Cordero, Julian Espinal Da Costa

## Estructura del repositorio

```
.
├── servicio/
│   ├── tcpsvc.py          # Servicio TCP (asyncio)
│   ├── tcpsvc.conf        # Configuración (host y puerto)
│   └── tcpsvc.service     # Unidad de systemd
├── ssh/
│   └── 01-hardening.conf  # Configuración segura de SSH
└── paquete/
    └── datos-estudiantes_1.0/
        ├── DEBIAN/control
        └── usr/local/bin/datos-estudiantes
```

## El servicio (`tcpsvc`)

- Escucha en un puerto TCP configurable (por defecto `5000`) y responde `ACK:` a cada línea recibida.
- Registra los eventos `CONNECT`, `DATA`, `ERROR` y `DISCONNECT`, además de las señales recibidas.
- Maneja `SIGTERM` y `SIGINT`: deja de aceptar conexiones, cierra las existentes y termina limpio.
- Escribe los logs a la salida estándar y `journald` los captura (`journalctl -u tcpsvc`).
- Corre como servicio de systemd, no como proceso interactivo (`Type=simple`).

### Instalación

```bash
# Usuario dedicado (sin shell ni home)
sudo useradd --system --no-create-home --shell /usr/sbin/nologin tcpsvc

# Directorios y permisos mínimos
sudo mkdir -p /opt/tcpsvc /etc/tcpsvc
sudo chown root:tcpsvc /opt/tcpsvc /etc/tcpsvc
sudo chmod 750 /opt/tcpsvc /etc/tcpsvc

# Archivos
sudo cp servicio/tcpsvc.py /opt/tcpsvc/
sudo cp servicio/tcpsvc.conf /etc/tcpsvc/
sudo cp servicio/tcpsvc.service /etc/systemd/system/
sudo chown root:tcpsvc /opt/tcpsvc/tcpsvc.py /etc/tcpsvc/tcpsvc.conf
sudo chmod 750 /opt/tcpsvc/tcpsvc.py
sudo chmod 640 /etc/tcpsvc/tcpsvc.conf

# Activar
sudo systemctl daemon-reload
sudo systemctl enable --now tcpsvc
systemctl status tcpsvc --no-pager
```

### Uso

```bash
echo "hola" | nc -w 1 localhost 5000     # responde: ACK: hola
journalctl -u tcpsvc -f                  # logs en vivo
```

Para cambiar el puerto, editar `/etc/tcpsvc/tcpsvc.conf` (`TCPSVC_PORT`) y reiniciar el servicio.

### Límites de recursos y seguridad de la unidad

| Directiva | Valor | Función |
|---|---|---|
| `User` / `Group` | `tcpsvc` | Ejecución sin privilegios de root |
| `Restart` / `RestartSec` | `on-failure` / `3` | Reinicio automático tras una caída |
| `MemoryMax` | `100M` | Límite de memoria |
| `CPUQuota` | `20%` | Límite de CPU |
| `TasksMax` | `50` | Límite de procesos e hilos |
| `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp` | activados | Aislamiento adicional |

Verificación de los límites aplicados por el kernel:

```bash
systemctl show tcpsvc -p MemoryMax,CPUQuotaPerSecUSec,TasksMax
cat /sys/fs/cgroup/system.slice/tcpsvc.service/{memory.max,cpu.max,pids.max}
```

## Acceso SSH seguro

`ssh/01-hardening.conf` desactiva el login de root y la autenticación por contraseña, y deja solo las llaves.

```bash
sudo cp ssh/01-hardening.conf /etc/ssh/sshd_config.d/
sudo sshd -t                 # validar sintaxis
sudo systemctl reload ssh
```

> **Importante:** antes de aplicarlo, comprobar que la llave pública está en `~/.ssh/authorized_keys` y probar el acceso desde otra terminal, sin cerrar la sesión actual.

## Paquete `.deb` (`datos-estudiantes`)

Programa en Python que muestra el ID, nombre y correo de los autores.

```bash
cd paquete
dpkg-deb --build --root-owner-group datos-estudiantes_1.0
dpkg-deb -I datos-estudiantes_1.0.deb          # ver información del paquete
sudo apt install ./datos-estudiantes_1.0.deb
datos-estudiantes
```

## Requisitos

- Ubuntu Server 26.04 LTS
- Python 3 (incluido en el sistema)
- `netcat` (`nc`), `tmux`, `htop` y `sysstat` para las pruebas y el monitoreo

