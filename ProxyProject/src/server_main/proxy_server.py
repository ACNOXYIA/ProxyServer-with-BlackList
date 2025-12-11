import socket
import threading
import signal
import config
import sys
import os

from src.shared import requests
from .proxy_server import http_tunneling, https_tunneling

from src.shared import crypto_utils, auth_protocol_utils
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.exceptions import InvalidTag

class Server:
    def __init__(self):
        self.blacklist = set()

        #Proxy server set
        signal.signal(signal.SIGINT, self.shutdown)
        self.serverSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.serverSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.serverSocket.bind((config.HOST_ADDR, config.HOST_PORT))
        self.serverSocket.listen(10)
        #multiple clients not implemented yet correctly 
        self.__clients = {}
        print(f"Server started on {config.HOST_ADDR}:{config.HOST_PORT}", flush=True)

        try:
            self.server_private_key = crypto_utils.load_private_key(
                "server_private.pem"
            )
            self.client_public_key  = crypto_utils.load_public_key(
                "client_public.pem"
            )
        except FileNotFoundError as e:
            print(f"FATAL: Key file not found. Control plane communication cannot start. {e}")
            sys.exit(1)

        self.controlSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.controlSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.controlSocket.bind((config.HOST_ADDR, config.CONTROL_PORT))
        self.controlSocket.listen(5)
        print(f"Control server started on {config.HOST_ADDR}:{config.CONTROL_PORT}", flush=True)

        self.command_registry = {
            b"ADD_IP": requests.AddIpRequest,
            b"DEL_IP": requests.DelIpRequest
            #will add more later
        }


    def _getClientName(self, client_address):
        return f"client-{client_address[0]}:{client_address[1]}"
    
    def shutdown(self, sig, frame):
        print("\nShutting down server...")
        self.serverSocket.close()
        self.controlSocket.close()
        sys.exit(0)

    # [Proxy Logic]
    def run_proxy_server(self):
        while True:
            try:
                (clientSocket, client_address) = self.serverSocket.accept()
                t = threading.Thread(
                    name=self._getClientName(client_address),
                    target=self.proxy_thread,
                    args=(clientSocket, client_address),
                )
                t.daemon = True
                t.start()
            except OSError:
                break

    def proxy_thread(self, clientSocket, client_address):
        handler = None
        try:
            request = clientSocket.recv(config.MAX_REQUEST_LEN)
            if not request:
                return
            # Getting first line
            try:
                first_line = request.split(b"\n")[0]
                method = first_line.split(b" ")[0]
                url = first_line.split(b" ")[1]
            except (IndexError, TypeError):
                print(f"[{client_address}] Malformed packet. Closing connection.")
                return
            
            if method == b"CONNECT":
                print(
                    f"[{client_address}] Handling CONNECT request for: {url.decode(errors='ignore')}"
                )
                handler = https_tunneling(clientSocket, client_address, request, url)
            else:
                print(
                    f"[{client_address}] Handling HTTP request for: {url.decode(errors='ignore')}"   
                )
                handler = http_tunneling(clientSocket, client_address, request, url)

            #polymorphic call for the specific tunneling
            handler.handle()

        except Exception as e:
            print(f"[{client_address}] Unhandled error: {e}")
        finally:
            print(f"[{client_address}] Closing connection.")
            clientSocket.close()
    

    # [Admin Logic]
    def run_control_server(self):
        while True:
            try:
                (adminSocket, adminAddr) = self.controlSocket.accept()
                t = threading.Thread(
                    target = self.handle_control_thread,
                    args=(adminSocket, adminAddr)
                )
                t.daemon = True
                t.start()
            except OSError:
                break


    def handle_control_thread(self, adminSocket: socket, adminAddr):
        print(f"[Admin] Connection from {adminAddr}")
        session_key = None
        try:
            # 1.Key exchange
            session_key = crypto_utils.derive_session_key(
                self.server_private_key, self.client_public_key
            )
            aead = AESGCM(session_key)
            
            # 2.Authentication
            encrypted_auth_bytes = adminSocket.recv(1024)
            if not encrypted_auth_bytes:
                raise Exception("Client disconnected before entering password")
                
            decrypted_auth_bytes = crypto_utils.decrypt_message(session_key, encrypted_auth_bytes)

            if not auth_protocol_utils.verify_password(
                decrypted_auth_bytes,
                config.ADMIN_PASSWORD,
                config.ADMIN_SALT
            ):
                err = b"ERROR: Auth failed"
                adminSocket.sendall(crypto_utils.encrypt_message(session_key, err))
                raise Exception("Invalid password")
            
            auth_ok_msg = b"OK: Auth successful"
            adminSocket.sendall(crypto_utils.encrypt_message(session_key, auth_ok_msg))
            print(f"[Admin] Admin authenticated from {adminAddr}")

            #Command loop
            while True:
                encrypted_cmd_block = adminSocket.recv(1024)
                if not encrypted_cmd_block:
                    break #Disconnect
                cmd_bytes = crypto_utils.decrypt_message(
                    session_key, encrypted_cmd_block
                )
                #Command parsing to get request and payload
                try:
                    cmd_str, payload = cmd_bytes.split(b" ", 1)
                except ValueError:
                    cmd_str, payload = cmd_bytes, b"" 
                
                cmd_class = self.command_registry.get(cmd_str.upper())

                if cmd_class:
                    cmd_object = cmd_class(payload)
                    response = cmd_object.execute(self.blacklist)
                else:
                    response = b"ERROR: unknown command"

                adminSocket.sendall(crypto_utils.encrypt_message(session_key, response))
            
        except Exception as e:
            print(f"[Admin] Error: {e}")
            if session_key and adminSocket:
                try:
                    err = f"Error: {e}".encode()
                    adminSocket.sendall(crypto_utils.encrypt_message(session_key, err))
                except: pass
        finally:
            print(f"[Admin] Closing connection from {adminAddr}")
            adminSocket.close()

    def run(self):
        #Control thread (background)
        control_thread = threading.Thread(target=self.run_control_server)

        self.run_proxy_server
            
        

   

if __name__ == "__main__":
    server = Server()
    server.run()
