import uuid
import json
import socket
import threading
from datetime import datetime
import time
import boto3
from botocore.exceptions import ClientError

start_time = time.time()
HOST = "0.0.0.0"
PORT = 9000
TABLE_NAME = "smartparcel-parcels-20210001377"

dynamodb = boto3.resource("dynamodb", region_name="ap-southeast-2")
table = dynamodb.Table(TABLE_NAME)

VALID_STATUSES = {"registered", "picked_up", "in_transit", "delivered"}

def udp_listener():
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.bind(("0.0.0.0", 9001))

    print("UDP health check running on port 9001")

    while True:
        data, addr = udp_sock.recvfrom(1024)

        uptime = int(time.time() - start_time)

        response = {
            "status": "healthy",
            "uptime_seconds": uptime
        }

        udp_sock.sendto(json.dumps(response).encode(), addr)

def log_request(action, parcel_id, client_ip):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] {action.upper()} {parcel_id} from {client_ip}")


def make_response(payload):
    return json.dumps(payload).encode("utf-8")


def get_parcel(parcel_id):
    try:
        response = table.get_item(Key={"parcel_id": parcel_id})
        return response.get("Item")
    except ClientError:
        return None


def generate_parcel_id():
    return "PKG-" + uuid.uuid4().hex[:8].upper()


def handle_request(request, client_ip):
    action = request.get("action")
    data = request.get("data", {})

    if action == "register":
        required = ["sender", "receiver", "address", "email"]
        for field in required:
            if field not in data or not str(data[field]).strip():
                return {"status": "error", "message": f"Missing field: {field}"}

        parcel_id = generate_parcel_id()

        item = {
            "parcel_id": parcel_id,
            "sender": data["sender"],
            "receiver": data["receiver"],
            "address": data["address"],
            "email": data["email"],
            "status": "registered"
        }

        table.put_item(Item=item)
        log_request("register", parcel_id, client_ip)

        return {"status": "ok", "parcel_id": parcel_id}

    elif action == "lookup":
        parcel_id = data.get("parcel_id")
        item = get_parcel(parcel_id)

        if not item:
            return {"status": "error", "message": "Parcel not found"}

        log_request("lookup", parcel_id, client_ip)
        return {"status": "ok", "parcel": item}

    elif action == "update_status":
        parcel_id = data.get("parcel_id")
        new_status = data.get("new_status")

        if new_status not in VALID_STATUSES:
            return {"status": "error", "message": "Invalid status"}

        item = get_parcel(parcel_id)
        if not item:
            return {"status": "error", "message": "Parcel not found"}

        table.update_item(
            Key={"parcel_id": parcel_id},
            UpdateExpression="SET #s = :s",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":s": new_status}
        )

        log_request("update_status", parcel_id, client_ip)
        return {"status": "ok", "parcel_id": parcel_id, "new_status": new_status}

    return {"status": "error", "message": "Unknown action"}


def handle_client(conn, addr):
    client_ip = addr[0]

    with conn:
        data = conn.recv(4096)

        if not data:
            return

        try:
            request = json.loads(data.decode("utf-8"))
            response = handle_request(request, client_ip)
        except json.JSONDecodeError:
            response = {"status": "error", "message": "Malformed JSON"}
        except Exception as e:
            response = {"status": "error", "message": str(e)}

        conn.sendall(make_response(response))


def main():
    # start UDP thread
    udp_thread = threading.Thread(target=udp_listener, daemon=True)
    udp_thread.start()

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen(5)

    print(f"Threaded server running on {HOST}:{PORT}")

    while True:
        conn, addr = server_socket.accept()
        thread = threading.Thread(target=handle_client, args=(conn, addr))
        thread.start()

if __name__ == "__main__":
    main()
