"""Optional Windows host relay for the existing unpublished Docker Desktop worker.

Only 127.0.0.1 on either side. No HTTP parsing, disk buffers or request logging.
"""
import os
import socketserver
from subprocess import PIPE, Popen
from threading import Thread

COPY = """
import os, socket, sys, threading
sock = socket.create_connection(('127.0.0.1', int(sys.argv[1])), 5)
sock.settimeout(500)
def upload():
    try:
        while data := os.read(0,65536):
            sock.sendall(data)
        sock.shutdown(socket.SHUT_WR)
    except OSError:
        pass
threading.Thread(target=upload,daemon=True).start()
try:
    while data := sock.recv(65536):
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
except OSError:
    pass
"""


class Connection(socketserver.BaseRequestHandler):
    def handle(self):
        with Popen(["docker","exec","-i","yoho-p0-python","python","-c",COPY,
                    str(self.server.worker_port)], stdin=PIPE,stdout=PIPE) as worker:
            def upload():
                try:
                    while data := self.request.recv(65536):
                        worker.stdin.write(data)
                        worker.stdin.flush()
                except (OSError,ValueError):
                    pass
                finally:
                    worker.stdin.close()
            Thread(target=upload,daemon=True).start()
            try:
                while data := os.read(worker.stdout.fileno(),65536):
                    self.request.sendall(data)
            except OSError:
                pass
            finally:
                if worker.poll() is None:
                    worker.terminate()


def relay(port=8000,worker_port=8000):
    server=socketserver.ThreadingTCPServer(("127.0.0.1",port),Connection)
    server.daemon_threads=True
    server.worker_port=worker_port
    return server


if __name__=="__main__":
    with relay() as server:
        print("Dashboard relay on http://127.0.0.1:8000/ · Ctrl+C to stop")
        server.serve_forever()
