import json
import socket
from datetime import datetime

import boto3
from botocore.exceptions import ClientError

HOST = "0.0.0.0"
PORT = 9000
TABLE_NAME = "smartparcel-parcels-20210001377"

dynamodb = boto3.resource("dynamodb", region_name="ap-southeast-2")
table = dynamodb.Table(TABLE_NAME)

VALID_STATUSES = {"registered", "picked_up", "in_transit", "delivered"}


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
    return "PKG-" + datetime.now().strftime("%Y%m%d%H%M%S")


def handle_register(data, client_ip):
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


def handle_lookup(data, client_ip):
    parcel_id = data.get("parcel_id")

    if not parcel_id:
        return {"status": "error", "message": "Missing field: parcel_id"}

    item = get_parcel(parcel_id)
    if not item:
        return {"status": "error", "message": "Parcel not found"}

    log_request("lookup", parcel_id, client_ip)
    return {"status": "ok", "parcel": item}


def handle_update_status(data, client_ip):
    parcel_id = data.get("parcel_id")
    new_status = data.get("new_status")

    if not parcel_id:
        return {"status": "error", "message": "Missing field: parcel_id"}

    if not new_status:
        return {"status": "error", "message": "Missing field: new_status"}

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


def process_request(request, client_ip):
    action = request.get("action")
    data = request.get("data", {})

    if action == "register":
        return handle_register(data, client_ip)

    if action == "lookup":
        return handle_lookup(data, client_ip)

    if action == "update_status":
        return handle_update_status(data, client_ip)

    return {"status": "error", "message": "Unknown action"}


def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen(5)

    print(f"TCP server listening on {HOST}:{PORT}")

    while True:
        conn, addr = server_socket.accept()
        client_ip = addr[0]

        with conn:
            data = conn.recv(4096)

            if not data:
                continue

            try:
                request = json.loads(data.decode("utf-8"))
                response = process_request(request, client_ip)
            except json.JSONDecodeError:
                response = {"status": "error", "message": "Malformed JSON"}
            except Exception as e:
                response = {"status": "error", "message": f"Server error: {str(e)}"}

            conn.sendall(make_response(response))


if __name__ == "__main__":
    main()
