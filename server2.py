import socket
import threading
import uuid
import time

import networking

class Server:
    def __init__(self, host, port):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.shutdown_event = threading.Event()

        self.client_threads = []
        self.client_names = set()
        self.username_lock = threading.Lock()
        self.clients = {}
        self.rooms = {}
        self.host = host
        self.port = port

        

    def print_message(self, raw_message, identity):
        print(raw_message, identity)



    def client_manager(self):
        # primary thread, will spawn new threads to handle client intake. 
        while not self.shutdown_event.is_set():
            try:
                client_socket, client_address = self.socket.accept()

                client_id = str(uuid.uuid4())
                self.clients[client_id] = {
                    "socket" : client_socket,
                    "address": client_address,
                    "username": None,
                    "authenticated": False,
                    "room" : "general",
                    "id" : client_id
                }
                self.rooms.setdefault("general", []).append(client_id)

                thread = threading.Thread(
                target=networking.client_handler,
                args=(self, self.clients[client_id])
            )

                self.client_threads.append(thread)
                thread.start()
                                
            except socket.timeout:
                continue

            except OSError:
                if self.shutdown_event.is_set():
                    break
                raise

    def remove_client(self, client_info):
        client_id = client_info["id"]
        room = client_info["room"]

        if client_info["username"] is not None:
            with self.username_lock:
                self.client_names.discard(
                    client_info["username"].casefold()
                )

        if client_id in self.clients:
            del self.clients[client_id]

        if room in self.rooms and client_id in self.rooms[room]:
            self.rooms[room].remove(client_id)

        client_info["socket"].close()

    # recieve messages and send messages are inherently separate from the primary coding block. 
    # As such, will be imported in for script cleanliness

    def bind_server(self):
        try:
            self.socket.bind((self.host, self.port))
            print("Bind Successful")
        except OSError as error:
            print(error)
            raise Exception("Socket Unavailable")


    def start_listener(self):
        self.socket.listen(20)
        self.socket.settimeout(5)

    def shutdown(self):
        self.shutdown_event.set()
        networking.broadcast(self.clients, "SHUTDOWN")


        # Stop accepting new connections
        self.socket.close()

        # Unblock outstanding client handlers
        for client in list(self.clients.values()):
            try:
                client["socket"].shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

            try:
                client["socket"].close()
            except OSError:
                pass


if __name__ == "__main__":
    HOST = "0.0.0.0"
    PORT = 5000

    server = Server(HOST, PORT)
    server.bind_server()
    server.start_listener()

    manager_thread = threading.Thread(target=server.client_manager)

    try:
        manager_thread.start()
        manager_thread.join()

    except KeyboardInterrupt:
        server.shutdown()

    finally:
        if manager_thread.is_alive():
            server.shutdown()
            manager_thread.join()

        for thread in server.client_threads:
            thread.join()

        print("Server Down")