from abc import ABC, abstractmethod

#Abstract class for polymorphism to tidy up code
class base_tunneling:
    def __init__(self, clientSocket, client_address, request, url):
        self.clientSocket = clientSocket
        self.client_address = client_address
        self.request = request
        self.url = url
    @abstractmethod
    def handle(self):
        pass