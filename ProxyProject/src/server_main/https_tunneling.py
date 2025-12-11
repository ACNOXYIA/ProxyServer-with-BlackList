from .base_tunneling import base_tunneling
import socket
import config

class https_tunneling(base_tunneling):
    def handle(self):
        try:
            try:
                webserver_bytes, port_bytes = self.url.split(b":")
                port = int(port_bytes)
                webserver = webserver_bytes.decode()
            except (ValueError, TypeError):
                print(
                    f"[{self.client_address}] Malformed CONNECT packet at URL: {self.url.decode(errors='ignore')}"
                )
                return
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(config.CONNECTION_TIMEOUT)
                s.connect((webserver, port))
                self.clientSocket.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
                self.clientSocket.setblocking(False)
                s.setblocking(False)

                print(f"[{self.client_address}] Tunnel established to {webserver}:{port}")
                while True:
                    # Try reading from client and sending to server
                    try:
                        data = self.lientSocket.recv(config.MAX_REQUEST_LEN)
                        if data:
                            s.sendall(data)
                        else:
                            break  # Client disconnected
                    except (socket.error, BlockingIOError):
                        pass  # No data from client

                    # Try reading from server and sending to client
                    try:
                        data = s.recv(config.MAX_REQUEST_LEN)
                        if data:
                            self.clientSocket.sendall(data)
                        else:
                            break  # Server disconnected
                    except (socket.error, BlockingIOError):
                        pass  # No data from server
        except socket.error as e:
            print(f"[{self.client_address}] CONNECT Socket error: {e}")
        except Exception as e:
            print(f"[{self.client_address}] Error in CONNECT handler: {e}")