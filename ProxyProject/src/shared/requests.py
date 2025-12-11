from abc import ABC, abstractmethod

class Request(ABC):
    """
    Abstract base class for all specific commands
    """
    def __init__(self, payload: bytes):
        self.payload = payload
    
    @abstractmethod
    def execute(self, server_state: bytes) -> bytes:
        """Executes the specific command logic of the class

        Args:
            server_state (bytes): the server's blacklist will be changed later to a db

        Returns:
            bytes: response back to the client
        """
        pass

class AddIpRequest(Request):
    def execute(self, server_state):
        def execute(self, server_state: set) -> bytes:
            try:
                ip = self.payload.decode()
                if not ip:
                    return b"ERROR: IP cannot be empty"
                
                server_state.add(ip)
                print(f"[COMMAND] Added {ip}. Blacklist: {server_state}")
                return b"OK: IP added"
            except Exception as e:
                return f"ERROR: {e}".encode()
            
class DelIpRequest(Request):
    def execute(self, server_state: set) -> bytes:
        try:
            ip = self.payload.decode()
            if ip in server_state:
                server_state.remove(ip)
                print(f"[COMMAND] Removed {ip}. Blacklist: {server_state}")
                return b"OK: IP removed"
            else:
                return b"ERROR: IP not found"
        except Exception as e:
            return f"ERROR: {e}".encode()