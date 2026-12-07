#!/usr/bin/env python3
import asyncio, logging, os, signal, sys

HOST = os.environ.get("TCPSVC_HOST", "0.0.0.0")
PORT = int(os.environ.get("TCPSVC_PORT", "5000"))

logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                    format="%(levelname)s %(message)s")
log = logging.getLogger("tcpsvc")
clients = set()

async def handle(reader, writer):
    peer = writer.get_extra_info("peername")
    ip, port = peer[0], peer[1]
    clients.add(writer)
    log.info("CONNECT %s:%s", ip, port)
    try:
        while True:
            data = await reader.readline()
            if not data:
                break
            msg = data.decode(errors="replace").strip()
            log.info("DATA %s:%s bytes=%d msg=%r", ip, port, len(data), msg[:100])
            writer.write(b"ACK: " + data)
            await writer.drain()
    except Exception as e:
        log.error("ERROR %s:%s %s", ip, port, e)
    finally:
        clients.discard(writer)
        writer.close()
        log.info("DISCONNECT %s:%s", ip, port)

async def main():
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()

    def on_signal(sig):
        log.info("SIGNAL %s recibida, cerrando limpio", sig.name)
        stop.set()

    for s in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(s, on_signal, s)

    server = await asyncio.start_server(handle, HOST, PORT)
    log.info("LISTENING en %s:%d", HOST, PORT)
    await stop.wait()

    server.close()
    for w in list(clients):
        w.close()
    await server.wait_closed()
    log.info("STOPPED limpio")

asyncio.run(main())