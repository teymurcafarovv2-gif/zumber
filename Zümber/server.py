import socket

HOST = "127.0.0.1"
PORT = 5050


def start_socket_server():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((HOST, PORT))
        server_sock.listen(5)
        print(f"Socket server listening on {HOST}:{PORT}...")

        while True:
            conn, addr = server_sock.accept()
            with conn:
                chunks = []
                while True:
                    data = conn.recv(4096)
                    if not data:
                        break
                    chunks.append(data)

                raw = b"".join(chunks)
                if raw:
                    print("\n--- RECEIVED ---")
                    print(raw.decode("utf-8", errors="replace"))


if __name__ == "__main__":
    start_socket_server()