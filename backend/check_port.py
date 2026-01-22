import socket

def check_port(host, port):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        s.connect((host, port))
        print(f"Port {port} is OPEN")
        s.close()
    except Exception as e:
        print(f"Port {port} is CLOSED or unreachable: {e}")

check_port("localhost", 8000)
