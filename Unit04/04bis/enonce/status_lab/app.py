"""status_lab : petit serveur local qui imite les parties de httpbin.org et de JSONPlaceholder utilisées par
l'exercice 3 de l'Unit 04bis, pour travailler SANS internet et sans dépendre d'un site tiers.

  GET|POST|... /status/{code}   répond avec ce code (3xx : en-tête Location ; 204/304 : sans corps ; 429 : Retry-After)
  GET          /get             200 + JSON ; toute autre méthode -> 405 avec l'en-tête Allow: GET (FastAPI le fait seul)
  GET          /posts/{id}      200 si id <= 100, sinon 404 avec le corps {} (comme JSONPlaceholder)
  GET          /health          200
"""
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

app = FastAPI(title="status_lab (Unit 04bis)", docs_url="/docs")

REDIRECTS = {301, 302, 303, 307, 308}
NO_BODY = {204, 304}
TEAPOT = "I'm a teapot"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/get")
def get(request: Request):
    return {"url": str(request.url), "headers": {k: v for k, v in request.headers.items() if k in ("host", "user-agent")}}


@app.get("/posts/{post_id}")
def post(post_id: int):
    if post_id > 100:
        return JSONResponse({}, status_code=404)
    return {"id": post_id, "title": f"post {post_id}"}


@app.api_route("/status/{code}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
def status(code: int):
    """Renvoie exactement le code demandé (100-599), avec les en-têtes que ce code impose."""
    if not 100 <= code <= 599:
        return JSONResponse({"detail": "code must be 100..599"}, status_code=400)
    headers = {}
    if code in REDIRECTS:
        headers["Location"] = "/get"        # le client qui suit les redirections finit sur /get (200)
    if code == 429:
        headers["Retry-After"] = "1"
    if code in NO_BODY or code < 200:
        return Response(status_code=code, headers=headers)
    if code == 418:
        return Response(content=f"\n    -=[ teapot ]=-\n    {TEAPOT}\n", status_code=418, media_type="text/plain", headers=headers)
    return JSONResponse({"status": code}, status_code=code, headers=headers)
