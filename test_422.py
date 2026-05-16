import urllib.request, json, urllib.error
req = urllib.request.Request('http://127.0.0.1:8000/users/', data=json.dumps({'name':'User', 'skills':''}).encode('utf-8'), headers={'Content-Type': 'application/json'}, method='POST')
try:
    print(urllib.request.urlopen(req).read().decode())
except urllib.error.HTTPError as e:
    print(e.read().decode())
