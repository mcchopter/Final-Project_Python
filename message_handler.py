
import networking


def username_available(server, username):
    return not any(
        client["username"] is not None
        and client["username"].casefold() == username.casefold()
        for client in server.clients.values()
    )


def message_handler(server, client_info, raw_message):

    match raw_message["TYPE"]:

        case "COMMAND":
            command_type = raw_message["PAYLOAD"]["CONTENT"]
            args = raw_message["PAYLOAD"]["ARGS"]

            # Registration state
            if client_info["username"] is None:

                if command_type == "USERNAME":
                    username = args.strip()

                    if not username:
                        message = "Username cannot be empty"
                        accepted = False

                    elif len(username) > 20:
                        message = "Username must be 20 characters or fewer"
                        accepted = False

                    else:
                        with server.username_lock:
                            if username.casefold() not in server.client_names:
                                server.client_names.add(username.casefold())
                                client_info["username"] = username
                                accepted = True
                            else:
                                accepted = False

                        if accepted:
                            networking.send_message(
                                client_info["socket"],
                                "CHAT",
                                "SERVER",
                                {"MESSAGE": f"Welcome, {username}"}
                            )

                            networking.broadcast(server.clients, "CHAT", client_info, 
                                                 {"MESSAGE" : f"{username} has entered the server."})
                            return True

                        message = "Username is already taken"

                    networking.send_message(
                        client_info["socket"],
                        "CHAT",
                        "SERVER",
                        {"MESSAGE": message}
                    )

                elif command_type == "EXIT":
                    return False

                else:
                    networking.send_message(
                        client_info["socket"],
                        "CHAT",
                        "SERVER",
                        {"MESSAGE": "Please enter a username first"}
                    )

                return True
            # Normal command processing
            match command_type:

                case "JOIN":
                    target = args.strip()
                    client_id = client_info["id"]
                    current_room = client_info["room"]

                    if target and target != current_room:
                        server.rooms.setdefault(target, [])

                        server.rooms[current_room].remove(client_id)
                        server.rooms[target].append(client_id)

                        client_info["room"] = target

                        networking.send_message(
                            client_info["socket"],
                            "CHAT",
                            "SERVER",
                            {"MESSAGE": f"JOINED {target}"}
                        )

                case "WHO":
                    members = [
                        server.clients[client_id]["username"]
                        for client_id in server.rooms[client_info["room"]]
                    ]

                    networking.send_message(
                        client_info["socket"],
                        "CHAT",
                        f"In room {client_info['room']}",
                        {"MESSAGE": members}
                    )

                case "BROADCAST":
                    networking.broadcast(
                        server.clients,
                        "CHAT",
                        client_info,
                        {"MESSAGE": args}
                    )

                case "RENAME":
                    new_username = args.strip()
                    old_username = client_info["username"]

                    if not new_username:
                        message = "Username cannot be empty"

                    elif len(new_username) > 20:
                        message = "Username must be 20 characters or fewer"

                    else:
                        with server.username_lock:
                            normalized = new_username.casefold()

                            if normalized in server.client_names:
                                message = "Username is already taken"

                            else:
                                server.client_names.remove(old_username.casefold())
                                server.client_names.add(normalized)

                                client_info["username"] = new_username

                                message = f"Username changed to {new_username}"

                    networking.send_message(
                        client_info["socket"],
                        "CHAT",
                        "SERVER",
                        {"MESSAGE": message}
                    )

                    networking.broadcast(server.clients, "CHAT", client_info, {"MESSAGE" : f"{old_username} has changed to {new_username}"})

                case "EXIT":
                    return False

        case "CHAT":
            if client_info["username"] is None:
                networking.send_message(
                    client_info["socket"],
                    "CHAT",
                    "SERVER",
                    {"MESSAGE": "Please enter a username first"}
                )
                return True

            room = client_info["room"]

            for client_id in server.rooms[room]:
                if client_id != client_info["id"]:
                    client = server.clients[client_id]

                    networking.send_message(
                        client["socket"],
                        "CHAT",
                        client_info["username"],
                        {"MESSAGE": raw_message["PAYLOAD"]["MESSAGE"]}
                    )

    return True
