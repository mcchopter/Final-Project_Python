
import socket
import threading
import json

def receive_messages(sock):
    buffer = b""

    while True:
        data = sock.recv(1024)

        if not data:
            break

        buffer += data

        while b"\n" in buffer:
            raw_message, buffer = buffer.split(b"\n", 1)

            if not raw_message:
                continue

            message = json.loads(raw_message.decode("utf-8"))
            yield message


def send_message(sock, message_type, payload=None):
    message = {
        "TYPE": message_type,
        "PAYLOAD": payload if payload is not None else {}
    }

    encoded = json.dumps(message).encode("utf-8") + b"\n"
    sock.sendall(encoded)


def listen_server(sock, shutdown_event):
    try:
        for message in receive_messages(sock):
            match message["TYPE"]:
                case "CHAT":
                    
                    print(f'{message["FROM"]}: {message["PAYLOAD"]["MESSAGE"]}\n>', end="")

                case "SHUTDOWN":
                    print("Server is shutting down.")
                    shutdown_event.set()
                    break

                case _:
                    print(f"Server: {message}")

    except OSError:
        pass

    finally:
        shutdown_event.set()


HOST = "127.0.0.1"
PORT = 5000

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
shutdown_event = threading.Event()

try:
    client.connect((HOST, PORT))
    print("Connected to server.")

    listener = threading.Thread(
        target=listen_server,
        args=(client, shutdown_event),
        daemon=True
    )
    listener.start()

    while not shutdown_event.is_set():
        user_input = input("> ")

        if shutdown_event.is_set():
            break

        if user_input.startswith("/"):
            command = user_input[1:].split(maxsplit=1)

            send_message(client, "COMMAND", {
                "CONTENT": command[0].upper(),
                "ARGS": command[1] if len(command) > 1 else ""
            })

        else:
            send_message(client, "CHAT", {
                "MESSAGE": user_input
            })
except KeyboardInterrupt:
    pass

finally:
    shutdown_event.set()
    send_message(client, "COMMAND", {"CONTENT" : "EXIT", "ARGS" : ""})
    client.close()
    print("Client disconnected.")
    
