import json
import socket
from concurrent.futures import ThreadPoolExecutor


HOST = "127.0.0.1"
PORT = 9000


def register_client(i):
    message = {
        "action": "register",
        "data": {
            "sender": f"Sender-{i}",
            "receiver": f"Mardan Ali {i}",
            "address": f"Dubai Marina {i}",
            "email": f"mardan{i}@example.com"
        }
    }

    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((HOST, PORT))
        client_socket.sendall(json.dumps(message).encode("utf-8"))

        response = client_socket.recv(4096).decode("utf-8")
        client_socket.close()

        return f"Client {i}: {response}"

    except Exception as e:
        return f"Client {i}: Error - {e}"


def main():
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(executor.map(register_client, range(1, 6)))

    print("Load test results:")
    for result in results:
        print(result)


if __name__ == "__main__":
    main()
