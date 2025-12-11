from .base_tunneling import base_tunneling
import socket
import config

class http_tunneling(base_tunneling):
    def handle(self):
        try:
            http_pos = self.url.find(b"://")
            if http_pos == -1:
                temp = self.url
            else:
                temp = self.url[(http_pos + 3) :]
            port_pos = temp.find(b":")
            webserver_pos = temp.find(b"/")

            if webserver_pos == -1:
                webserver_pos = len(temp)

            webserver = b""
            port = -1
            if port_pos == -1 or webserver_pos < port_pos:
                port = 80
                webserver = temp[:webserver_pos]
            else:
                port = int((temp[(port_pos + 1) :])[: webserver_pos - port_pos - 1])
                webserver = temp[:port_pos]
            # end of url parsing

            # decode for connect call
            webserver_str = webserver.decode()

            # socket proxy -> webserver
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.connect((webserver_str, port))
                    s.sendall(self.request)
                except socket.timeout:
                    print(f"[{self.client_address}] Timeout connecting to {webserver_str}")
                    return
                except socket.gaierror:
                    print(f"[{self.client_address}] DNS lookup failed for {webserver_str}")
                    return
                except socket.error as e:
                    print(
                        f"[{self.client_address}] Error connecting to {webserver_str}: {e}"
                    )
                    return
                
                try:
                    while True:
                        data = s.recv(config.MAX_REQUEST_LEN)
                        if len(data) > 0:
                            self.clientSocket.send(data)  # send to browser/client
                        else:
                            break
                except socket.error as e:
                    print(f"[{self.client_address}] Socket error during transmission: {e}")
        except Exception as e:
            print(f"[{self.client_address}] unhandled error in HTTP handler: {e}")