import socket

HOST = "127.0.0.1"
PORT = 9001

udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

udp_sock.sendto(b"ping", (HOST, PORT))

response, _ = udp_sock.recvfrom(1024)

print(response.decode())
