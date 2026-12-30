import json
import requests
from flask import Flask, request,Response,jsonify

app = Flask(__name__)

UPSTREAM_BASE = "https://storeapi.kobo.com"
HOP_BY_HOP= {
    "host",
    "connection",
    "keep-alive",
    "proxy-authentication",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "content-length"
}

def rewrite_urls(text: str) -> str:
    public_base = f"http://{request.host}"
    return text.replace("https://storeapi.kobo.com",public_base)


#Currently sends back a captured sample response from kobo server for adding a book to the library
@app.route("/v1/library/sync",methods=["GET"])
def test_reply():
    with open("AddTestBookToLib.json") as jf:
        data = json.load(jf)

    incoming_token = request.headers.get("X-Kobo-Synctoken")
    payload = json.dumps(data).encode("utf-8")

    headers = {
        "Content-Type": "application/json; charset=utf8",
        "Cache-Control": "private, max-age=0, no-cache",
        "x-kobo-apitoken": "e30=",
        "x-kobo-synctoken": incoming_token,
        "x-kobo-sync-mode": "delta",
        "x-kobo-recent-reads": "0",
    }

    print("=== MOCK SYNC -> KOBO ===")
    print("Returned items:",len(data))
    print("x-kobo-synctoken:",incoming_token)
    
    return Response(payload,status=200,headers=headers)


#TEST ROUTE FOR FETCHING METADATA OF TEST BOOK
@app.route("/v1/library/cf47be19-efc2-42a4-8e4b-6489319797a6/metadata",methods=["GET"])
def test_metadata_reply():
    with open("testbookmetadata.json") as jf:
        data = json.load(jf)

    incoming_token = request.headers.get("X-Kobo-Synctoken")
    payload = json.dumps(data).encode("utf-8")

    headers = {
        "Content-Type": "application/json; charset=utf8",
        "Cache-Control": "private, max-age=0, no-cache",
        "x-kobo-apitoken": "e30=",
        "x-kobo-synctoken": incoming_token,
        "x-kobo-sync-mode": "delta",
        "x-kobo-recent-reads": "0",
    }

    print("=== MOCK SYNC -> KOBO ===")
    print("Returned items:",len(data))
    print("x-kobo-synctoken:",incoming_token)
    
    return Response(payload,status=200,headers=headers)



@app.route("/",defaults={"path":"",},methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
def proxy(path: str):
    #This aknowledges any kobo deletion request. 
    #IMPORTANT: ONLY USE THIS WHEN REMOVING A BROKEN ENTRY FROM KOBO
    '''
    if request.method == "DELETE" and path.startswith("v1/library/"):
        print("=== LOCAL DELETE ACK -> KOBO ===")
        print("Path:", "/" + path)
        return Response(
            json.dumps({"RequestResult": "Success"}).encode("utf-8"),
            status=200,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "x-kobo-apitoken": "e30=",
            },
        )
    '''


    upstream_url = f"{UPSTREAM_BASE}/{path}"
    if request.query_string:
        upstream_url += f"?{request.query_string.decode('utf-8', errors='replace')}"
     
    forward_headers = {
        k: v for k, v in request.headers.items() if k.lower() not in HOP_BY_HOP
    }

    raw_body = request.get_data()

    print("=== KOBO -> PROXY ===")
    print("Method:", request.method)
    print("URL:", upstream_url)
    print("Headers:", forward_headers)
    print("Body:", raw_body[:2000])

    upstream_resp = requests.request(
        method=request.method,
        url=upstream_url,
        headers=forward_headers,
        data=raw_body,
        allow_redirects=False,
        timeout=30,
    )

    content_type = upstream_resp.headers.get("Content-Type", "")
    body = upstream_resp.content

    if "application/json" in content_type or "text/" in content_type:
        decoded = upstream_resp.text
        rewritten = rewrite_urls(decoded)
        body = rewritten.encode("utf-8")

    print("=== UPSTREAM -> KOBO ===")
    print("Status:", upstream_resp.status_code)
    print("Headers:", dict(upstream_resp.headers))
    #print("Body:", body[:2000])
    print("Body:", body)
    resp_headers = [
        (k, v)
        for k, v in upstream_resp.headers.items()
        if k.lower() not in HOP_BY_HOP and k.lower() != "content-encoding"
    ]

    return Response(body, status=upstream_resp.status_code, headers=resp_headers)



'''
@app.route("/echo",methods=['GET','POST'])
def echo():
    print("---------------------------")
    print("Method:",request.method)
    print("Headers:",dict(request.headers))
    print("Args:",request.args)
    print("Form:",request.form)
    print("Raw Data:",request.get_data())
    print("---------------------------")
    return "OK"
'''
if __name__ == "__main__":
    app.run(host="0.0.0.0",port=80,debug=False)



'''
TODO: start by figuring out a basic response template for the library sync request from kobo. Then
set it to respond to the kobo sync request url GET
'''