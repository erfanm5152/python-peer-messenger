from http.server import BaseHTTPRequestHandler, HTTPServer
import redis
import json

cache = redis.Redis(host='localhost', port=6379)


def check_unique_username(username):
    keys = cache.keys('*')
    if username in map(lambda key: key.decode('utf-8'), keys):
        return False
    return True


class STUNRequestHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        if self.path == '/register':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(eval(post_data.decode('utf-8')))
            username = data['username']
            address = data['address']
            if check_unique_username(username):
                cache.set(username, address)
                status_code = 200
                response = {'message': 'Registration successful'}
            else:
                status_code = 300
                response = {'message': 'This username exists'}
            self.send_response(status_code)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))

    def do_GET(self):
        if self.path == '/peers':
            keys = cache.keys('*')
            peers = [key.decode('utf-8') for key in keys]
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {'peers': peers}
            self.wfile.write(json.dumps(response).encode('utf-8'))
        elif self.path.startswith('/peer/'):
            username = self.path.split('/')[2]
            address = cache.get(username)
            if address:
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                response = {'username': username, 'address': address.decode('utf-8')}
                self.wfile.write(json.dumps(response).encode('utf-8'))
            else:
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                response = {'message': 'Peer not found'}
                self.wfile.write(json.dumps(response).encode('utf-8'))
        else:
            self.send_response(404)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {'message': 'not found'}
            self.wfile.write(json.dumps(response).encode('utf-8'))


if __name__ == '__main__':
    server_information = '', 8000
    print(cache.keys('*'))
    http_server = HTTPServer(server_information, STUNRequestHandler)
    print('server running on localhost port 8000')
    try:
        http_server.serve_forever()
    except KeyboardInterrupt:
        print('\n\nbye bye\ncache is removed!!!')
        cache.flushall()
