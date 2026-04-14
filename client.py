import json
import socket


HOST = "127.0.0.1"
PORT = 9000


def send_request(message):
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((HOST, PORT))
        client_socket.sendall(json.dumps(message).encode("utf-8"))

        response = client_socket.recv(4096).decode("utf-8")
        client_socket.close()

        return json.loads(response)

    except ConnectionRefusedError:
        print("Error: Could not connect to server. Make sure server.py is running.")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def main():
    register_message = {
        "action": "register",
        "data": {
            "sender": "Ali",
            "receiver": "Mardan Ali",
            "address": "Dubai Marina",
            "email": "mardan@example.com"
        }
    }

    print("Sending register request...")
    register_response = send_request(register_message)
    print(register_response)

    if not register_response or register_response.get("status") != "ok":
        return

    parcel_id = register_response["parcel_id"]

    lookup_message = {
        "action": "lookup",
        "data": {
            "parcel_id": parcel_id
        }
    }

    print("\nSending lookup request...")
    lookup_response = send_request(lookup_message)
    print(lookup_response)

    update_message = {
        "action": "update_status",
        "data": {
            "parcel_id": parcel_id,
            "new_status": "in_transit"
        }
    }

    print("\nSending update_status request...")
    update_response = send_request(update_message)
    print(update_response)

    print("\nSending lookup request again...")
    lookup_again_response = send_request(lookup_message)
    print(lookup_again_response)


if __name__ == "__main__":
    main()
