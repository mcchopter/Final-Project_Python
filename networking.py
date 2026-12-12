import json
import message_handler


def client_handler(server, client_info):
    try:
        for raw_message in receive_messages(client_info["socket"]):
            server.print_message(raw_message, client_info["id"])

            if not message_handler.message_handler(server, client_info, raw_message):
                break

    except OSError:
        if not server.shutdown_event.is_set():
            raise

    finally:
        server.remove_client(client_info)
        print(f"Client {client_info['id']} has left the server")
        
def broadcast(client_list, message_type, sender_info=None, payload=None):
    for client_id, client in list(client_list.items()):

        if sender_info and client_id == sender_info["id"]:
            continue

        sender = sender_info["username"] if sender_info else "SERVER"

        send_message(
            client["socket"],
            message_type,
            sender,
            payload
        )



def send_message(sock, message_type, sender="SERVER", payload=None):
    message = {
        "FROM": sender,
        "TYPE": message_type,
        "PAYLOAD": payload if payload is not None else {}
    }

    encoded = json.dumps(message).encode("utf-8") + b"\n"
    sock.sendall(encoded)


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
                    

