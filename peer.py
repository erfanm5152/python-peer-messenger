import json
import socket
import struct
import threading

import requests
from PIL import Image

server_url = "http://localhost:8000"
ENCODING = 'utf-8'
receiving_thread = threading.Thread()
sending_thread = threading.Thread()
end_flag = False
information = ''
host_address = ''
width = 256
height = 256
udp_timer = 0


def register(username, address):
    url = f"{server_url}/register"
    data = json.dumps({"username": username, "address": address})
    response = requests.post(url, json=data)
    if response.status_code == 200:
        print(response.json()['message'])
        return True
    else:
        print(response.json()['message'])
        return False


def get_peers(username):
    url = f"{server_url}/peers"
    response = requests.get(url)
    if response.status_code == 200:
        peers = response.json()["peers"]
        print("Peers:")
        for peer in peers:
            if peer != username:
                print(peer)
    else:
        print("Failed to get peers")


def get_peer(peername, username):
    if username == peername:
        print("Failed to get peer information")
        return False
    url = f"{server_url}/peer/{peername}"
    response = requests.get(url)
    data = response.json()
    if response.status_code == 200:
        print(f"Username: {data['username']} , Address: {data['address']}")
        return True, data['address']
    elif response.status_code == 404:
        print(response.json()['message'])
        return False, None
    else:
        print("Failed to get peer information")
        return False, None


def recv_message_text(tcp_socket):
    try:
        message = tcp_socket.recv(1024).decode(ENCODING)
        return message
    except ConnectionError:
        global end_flag
        print('A Connection error has occurred')
        end_flag = True
        exit(22)


def recv_thread(tcp_socket, udp_socket, host_username):
    global end_flag
    while not end_flag:
        text = recv_message_text(
            tcp_socket)  # FIXME dar entehaye har payam ye shomare bashe ke on be onvan ack ferstade beshe
        if text != 'exit':
            send_message(tcp_socket, 'ACK')
        if text == 'ACK':
            continue
        print(f"{host_username}: " + text)
        if text == 'img':
            receive_image_thread(udp_socket)
        if text == 'exit':
            end_flag = True
            break


def listen_text(tcp_socket, udp_socket, host_username):
    global receiving_thread
    try:
        receiving_thread = threading.Thread(target=recv_thread, args=(tcp_socket, udp_socket, host_username))
    except ConnectionError:
        global end_flag
        print('A Connection error has occurred')
        end_flag = True
        exit(22)


def send_message(tcp_socket, message):
    msg = message.encode(ENCODING)
    tcp_socket.send(msg)


def send_thread(tcp_socket, udp_socket):
    global end_flag
    while not end_flag:
        message = input('>')
        if message == 'img':
            path = input('>>path: ')
            send_image_thread(udp_socket, path)
        if message == 'exit':
            end_flag = True
        try:
            while True:
                send_message(tcp_socket, message)  # entehaye message ye adad
                ack = recv_message_text(tcp_socket)  # timer bayad estefade shavad
                if ack == 'ACK' or end_flag:
                    break
        except ConnectionError:
            print('A Connection error has occurred')
            end_flag = True
            exit(22)


def send_text(tcp_socket, udp_socket):
    global sending_thread
    try:
        sending_thread = threading.Thread(target=send_thread, args=(tcp_socket, udp_socket))
    except ConnectionError:
        global end_flag
        print('A Connection error has occurred')
        end_flag = True
        exit(22)


def image_to_matrix(image_path):
    image = Image.open(image_path).resize(size=(width, height))
    matrix = image.load()
    return matrix


def send_image(udp_socket, image_matrix):
    num_packets = width * height
    udp_socket.settimeout(1)
    packet_num = 0
    while packet_num < num_packets:
        packet_num_bytes = struct.pack('!I', packet_num)
        pixel_value = image_matrix[packet_num % width, packet_num // width]
        pixel_value_bytes_r = struct.pack('!B', pixel_value[0])
        pixel_value_bytes_g = struct.pack('!B', pixel_value[1])
        pixel_value_bytes_b = struct.pack('!B', pixel_value[2])

        packet = packet_num_bytes + pixel_value_bytes_r + pixel_value_bytes_g + pixel_value_bytes_b
        udp_socket.sendto(packet, host_address)
        try:
            ack = udp_socket.recv(4)
            ack_packet_num = struct.unpack('!I', ack)[0]
        except socket.timeout:
            continue

        if ack_packet_num == packet_num:
            packet_num += 1
        else:
            # print(ack_packet_num, packet_num)
            continue


def receive_image(udp_socket):
    num_packets = width * height
    image_matrix = [[0 for _ in range(width)] for _ in range(height)]

    packet_num = 0
    while packet_num < num_packets:
        packet, host_address = udp_socket.recvfrom(7)
        packet_num_received = struct.unpack('!I', packet[:4])[0]
        pixel_value = struct.unpack('!B', packet[4:5])[0], struct.unpack('!B', packet[5:6])[0], \
            struct.unpack('!B', packet[6:])[0]
        # udp_socket.sendto(struct.pack('!I', packet_num), host_address)
        # print(packet_num_received)
        if packet_num_received == packet_num:
            x = packet_num % width
            y = packet_num // width
            image_matrix[y][x] = pixel_value
            udp_socket.sendto(struct.pack('!I', packet_num), host_address)
            packet_num += 1
        else:
            udp_socket.sendto(struct.pack('!I', packet_num - 1), host_address)

    image = Image.new(size=(width, height), mode='RGB')
    for y in range(height):
        for x in range(width):
            pixel_value = image_matrix[y][x]
            image.putpixel((x, y), pixel_value)
    image.show()


def send_image_thread(udp_socket, image_path):
    try:
        threading.Thread(target=send_image, args=(udp_socket, image_to_matrix(image_path))).start()
    except ConnectionError:
        global end_flag
        print('A Connection error has occurred')
        end_flag = True
        exit(22)


def receive_image_thread(udp_socket):
    try:
        threading.Thread(target=receive_image, args=(udp_socket,)).start()
    except ConnectionError:
        global end_flag
        print('A Connection error has occurred')
        end_flag = True
        exit(22)


def start_chat(tcp_socket, udp_socket, host_username):
    print(f'connect to {host_username}')
    listen_text(tcp_socket, udp_socket, host_username)
    send_text(tcp_socket, udp_socket)

    sending_thread.start()
    receiving_thread.start()

    sending_thread.join()  # FIXME OSError: [WinError 10048] Only one usage of each socket address
    receiving_thread.join()
    tcp_socket.close()
    udp_socket.close()
    tcp_temp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    udp_temp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    tcp_temp_socket.bind(information)
    udp_temp_socket.bind(information)
    return tcp_temp_socket, udp_temp_socket


def timed_input(prompt, timeout):
    print(prompt, end='')

    result = None
    event = threading.Event()

    def input_thread():
        nonlocal result
        result = input()
        event.set()

    input_thread = threading.Thread(target=input_thread)
    input_thread.start()

    event.wait(timeout)

    if event.is_set():
        return result
    else:
        print(" Timeout! No input received.")
        return None


if __name__ == '__main__':
    username = ''
    address = ''
    tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_timer = udp_socket.gettimeout()
try:
    while True:
        try:
            username = input("name: ")
            address = input("address: ")
            port = input("port: ")
            flag = register(username, address + ":" + port)
            if flag:
                information = address, int(port)
                tcp_socket.bind(information)
                udp_socket.bind(information)
                break
        except requests.ConnectionError:
            print('Server is down')
            exit(1)
    while True:
        input_text = input('Are you looking for someone? y/n/exit : ')
        if input_text == 'y':
            while True:
                get_peers(username)
                peer_name = input('peer name: ')
                flag, host_address = get_peer(peer_name, username)
                if flag:
                    host_address = (host_address.split(':')[0], int(host_address.split(':')[-1]))
                    udp_socket.settimeout(15)
                    udp_socket.sendto(f'Do You want to connect to the user {username}? y/n'.encode(),
                                      host_address)
                    response = ''
                    try:
                        response = udp_socket.recv(1024).decode()
                    except socket.timeout:
                        response = 'busy'
                    if response == 'n':
                        print(f'{peer_name} dont want to connect')
                    elif response == 'busy':
                        print(f'{peer_name} is busy')
                    else:
                        tcp_socket.connect(host_address)
                        # udp_socket.connect(host_address)
                        tcp_socket, udp_socket = start_chat(tcp_socket, udp_socket, peer_name)
                        # time.sleep(5)
                        break
        elif input_text == 'n':
            while True:
                print('waiting for peers ...')
                udp_socket.settimeout(udp_timer)
                response, host_address = udp_socket.recvfrom(1024)
                print(response.decode())
                result = timed_input('>', 15)
                if result is None:
                    continue
                udp_socket.sendto(result.encode(), host_address)
                if result == 'y':
                    tcp_socket.connect(host_address)
                    # udp_socket.connect(host_address)
                    tcp_socket, udp_socket = start_chat(tcp_socket, udp_socket,
                                                        response.decode().split('?')[0].split(' ')[-1])
                    # time.sleep(5)
                    break
        else:
            exit(22)
except (ConnectionError, ValueError):
    print('A Connection error has occurred')
    end_flag = True
    exit(22)
