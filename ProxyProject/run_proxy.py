import config
import sys
from src.server_main.proxy_server import Server
if __name__ == "__main__":
    print("Booting up app....", flush=True)
  
    server = Server()
    server.run()

