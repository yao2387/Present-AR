import socket
import threading
import time
# import enum
import struct
import json

# class SockFlag(enum.Enum):
#     TRANSCRIPT = 0 
#     GESTURE_IDX = 1  
#     SLIDE_IDX = 2




class SocketServer:
    def __init__(self, ipaddr = "127.0.0.1", port =  25001 ):
        self._ipaddr = ipaddr
        self._port = port
        self._server = None
        self._clients = None
        self._running = False
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1) # Reduce delay
        self._server.bind((self._ipaddr, self._port))
        self._server.listen() # defalt: 5
        self._lock = threading.Lock()
        self._on_message = None
        self._on_error = None
        # self._callback = callback

    def start(self):
        """Start a simple TCP socket server """
        self._running = True
        self._clients = set()
        print(f"TCP Socket server listening on port {self._port}...") 
        while self._running :
            conn, addr = self._server.accept()
            conn.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY, 1) # Reduce delay for client
            print(f"Client connect from {addr}")
            self._clients.add(conn)

            # start a thread to handle communation with the client
            threading.Thread(target = self.receive , args=(conn,), daemon = True ).start()

    # TODO: receive slide index from unity
    def receive(self, conn):
        """Receive message from a connected client"""
        try: 
            while self._running:
                header = conn.recv(4) # the length of received message
                if not header:
                    break
                message_length = struct.unpack("!I", header)[0]
                data = b''
                while len(data) < message_length:
                    chunk = conn.recv(message_length - len(data))
                    if not chunk:
                        break
                    data += chunk
                try:
                    message_dict = json.loads(data.decode("utf-8"))
                    # print(f"Received message: {message_dict}")
                    if self._on_message:
                        self._on_message(message_dict)
                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")
                    if self._on_error:
                        self._on_error(e)

                time.sleep(0.005) # Reduce CPU usage but still maintain responsiveness
        finally:
            print("Client disconnected.")
            with self._lock:
                self._clients.discard(conn)
            conn.close()

        # return the index of slides
        # return json.loads(data.decode("utf-8"))

    def set_on_message(self, callback):
        self._on_message = callback

    def send(self, message_dict):
        """Send data to all connected unity clients"""

        #convert the data_to_send into right format
        # if isinstance(data, int):
        #     data = str(data)
        #     header = SockFlag.GESTURE_IDX
        # else:
        #     header = SockFlag.TRANSCRIPT

        # message_to_send = header.value.to_bytes(1, byteorder= 'big') + struct.pack("i", len(data)) + data.encode("utf-8")
        message = json.dumps(message_dict).encode("utf-8")
        length = struct.pack("!I", len(message))  # 4-byte big-endian
        message_to_send = length + message

        disconnected = set()
        with self._lock:
            for conn in self._clients:
                try:
                    conn.sendall(message_to_send)
                except (ConnectionResetError, BrokenPipeError):
                    disconnected.add(conn)
            self._clients.difference_update(disconnected)


    def stop(self):
        """ Stop the socket server"""
        self._running = False
        if self._server:
            self._server.close()
        with self._lock:
            for conn in self._clients:
                conn.close()
            self._clients.clear()
 


