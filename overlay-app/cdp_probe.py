import socket, base64, os, json, sys, hashlib, struct

def ws_connect(url):
    assert url.startswith('ws://')
    rest = url[5:]
    hostport, path = rest.split('/', 1)
    path = '/' + path
    host, port = hostport.split(':')
    s = socket.create_connection((host, int(port)), timeout=10)
    key = base64.b64encode(os.urandom(16)).decode()
    req = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {hostport}\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        "Sec-WebSocket-Version: 13\r\n\r\n"
    )
    s.sendall(req.encode())
    buf = b''
    while b'\r\n\r\n' not in buf:
        buf += s.recv(4096)
    if b'101' not in buf.split(b'\r\n')[0]:
        raise RuntimeError('handshake failed: ' + buf[:200].decode('latin-1'))
    return s

def send_text(s, payload):
    data = payload.encode()
    hdr = bytearray([0x81])
    n = len(data)
    if n < 126:
        hdr.append(0x80 | n)
    elif n < 65536:
        hdr.append(0x80 | 126); hdr += struct.pack('>H', n)
    else:
        hdr.append(0x80 | 127); hdr += struct.pack('>Q', n)
    mask = os.urandom(4)
    hdr += mask
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
    s.sendall(bytes(hdr) + masked)

def recv_exact(s, n):
    buf = b''
    while len(buf) < n:
        chunk = s.recv(n - len(buf))
        if not chunk:
            raise RuntimeError('closed')
        buf += chunk
    return buf

def recv_frame(s):
    b1, b2 = recv_exact(s, 2)
    opcode = b1 & 0x0F
    n = b2 & 0x7F
    if n == 126:
        n = struct.unpack('>H', recv_exact(s, 2))[0]
    elif n == 127:
        n = struct.unpack('>Q', recv_exact(s, 8))[0]
    payload = recv_exact(s, n) if n else b''
    return opcode, payload

def rpc(s, mid, method, params=None):
    send_text(s, json.dumps({'id': mid, 'method': method, 'params': params or {}}))
    while True:
        op, payload = recv_frame(s)
        if op == 1:
            msg = json.loads(payload.decode())
            if msg.get('id') == mid:
                return msg

if __name__ == '__main__':
    url = sys.argv[1]
    out_png = sys.argv[2] if len(sys.argv) > 2 else None
    s = ws_connect(url)
    expr = (
        "JSON.stringify({"
        "box: document.getElementById('box').style.display,"
        "text: document.getElementById('text').textContent,"
        "palm: (function(){try{return window.PalmSystem && window.PalmSystem.launchParams}catch(e){return 'ERR'}})(),"
        "wos: (function(){try{return window.webOSSystem && window.webOSSystem.launchParams}catch(e){return 'ERR'}})(),"
        "title: document.title,"
        "body: getComputedStyle(document.body).backgroundColor"
        "})"
    )
    r = rpc(s, 1, 'Runtime.evaluate', {'expression': expr, 'returnByValue': True})
    print('EVAL:', json.dumps(r.get('result', {}), ensure_ascii=False)[:1200])

    if out_png:
        r2 = rpc(s, 2, 'Page.captureScreenshot', {'format': 'png'})
        data = r2.get('result', {}).get('data')
        if data:
            open(out_png, 'wb').write(base64.b64decode(data))
            print('SCREENSHOT:', out_png, os.path.getsize(out_png), 'bytes')
        else:
            print('SCREENSHOT FAILED:', json.dumps(r2)[:400])
    s.close()
