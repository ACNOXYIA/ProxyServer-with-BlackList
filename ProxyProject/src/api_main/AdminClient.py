import socket
import sys
import os
import config
import getpass  
from src.shared import crypto_utils
from src.shared import auth_protocol_utils
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class AdminClient:
    def __init__(self):
            try:
                self.client_private_key = crypto_utils.load_private_key(
                    "admin_private.pem"
                )
                self.server_public_key = crypto_utils.load_public_key(
                    "server_public.pem"
                )
            except FileNotFoundError as e:
                print(
                    f"Error: Key file not found. Make sure client/server keys are in the root folder."
                )
                print(e)
                sys.exit(1)
            
            self.sock = None
            self.aead = None
            self.session_key = None
            self.is_authenticated = False

    def connect(self):
        """
         Connects to server and performs a ECDH key exchange
        """  
        try:

            self.session_key= crypto_utils.get_session_key(
                self.client_private_key, self.server_public_key
            )
            self.aead = AESGCM(self.session_key)
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((config.HOST_ADDR, config.CONTROL_PORT))

        except Exception as e:
            print(f"Admin connection error: {e}")
            sys.exit(1)
    def authenticate(self, password: str) -> bool:
        """Verify's admin by sending an auth request

        Args:
            password (str): It's 12345 for testing purposes 
        """
        if not self.sock:
            print("Error: Connect first!")
            return False

        auth_msg = auth_protocol_utils.create_auth_message(password)

        print("Authenticating...")
        response = self._send_encrypted(auth_msg)  

        if "OK: Auth successful" in response:
            self.is_authenticated = True
            print("Authentication successful.")
            return True
        else:
            print(f"Authentication failed: {response}")
            self.is_authenticated = False
            return False
    def _send_encrypted(self, data: bytes) -> str:
        """Utilizes the crypto utils functions to encrypt a message and receive the response

        Args:
            data (bytes): Payload

        Returns:
            str: the proxy server's response
        """
        if not self.sock or not self.session_key:
            raise Exception("Client is not connected. Use .connect() first!")

        try:
            encrypted_command = crypto_utils.encrypt_message(
                self.session_key, data
            )
            self.sock.sendall(encrypted_command)

            # 2. Receive and decrypt the response
            encrypted_response = self.sock.recv(4096)
            if not encrypted_response:
                return "Error: Server closed connection"

            response_bytes = crypto_utils.decrypt_message(
                self.session_key, encrypted_response
            )
            return response_bytes.decode()

        except Exception as e:
            return f"Command failed: {e}"
        
    def add_ip(self, ip_address: str):
        """sends a command to the proxy server to add an ip to the blacklist

        Args:
            ip_address (eg."1.2.3.4" only ipv4 currently): 
        """
        if not self.is_authenticated:
            print("Error: Must authenticate first.")
            return

        print(f"Sending command: ADD_IP {ip_address}")
        response = self._send_encrypted(f"ADD_IP {ip_address}".encode())
        print(f"Server response: {response}")
    
    #Add more commands here later + jump table implementation instead of inefficient ifs

    def close(self):
        if self.sock:
            print("Closing socket")
            self.sock.close()


    
    




            
    