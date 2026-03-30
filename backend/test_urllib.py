import urllib.request
import uuid

def upload():
    boundary = uuid.uuid4().hex
    body = b''.join([
        b'--', boundary.encode(), b'\r\n',
        b'Content-Disposition: form-data; name="file"; filename="test.csv"\r\n',
        b'Content-Type: text/csv\r\n\r\n',
        (b'duration,packet_count,byte_count,src_port,dst_port,protocol\n' * 5000),
        b'\r\n--', boundary.encode(), b'--\r\n'
    ])
    req = urllib.request.Request('http://localhost:8000/analyze-csv', data=body, headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
    try:
        res = urllib.request.urlopen(req)
        print(res.status, res.read())
    except urllib.error.HTTPError as e:
        print(e.code, e.read().decode())
upload()
