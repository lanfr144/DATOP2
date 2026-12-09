"""Métriques Prometheus (reprises du service rentals de l'Unit 04 ; base de l'Unit 08).

/metrics est INTERNE : la passerelle ne le route pas, Prometheus le lit directement sur le réseau Docker.
Le label "path" est le MODÈLE de la route (/rentals/{rental_id}), pas l'URL réelle : sinon chaque id créerait
une série de plus (explosion de cardinalité).
"""
import time

from fastapi import Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency", ["path"])
RENTALS_STARTED = Counter("rentals_started_total", "Rentals started")
REVENUE = Counter("rentals_revenue_eur_total", "Revenue in euros")


async def count_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    route = request.scope.get("route")
    path = route.path if route is not None else "unmatched"
    LATENCY.labels(path).observe(time.perf_counter() - start)
    REQUESTS.labels(request.method, path, str(response.status_code)).inc()
    return response


def metrics_endpoint() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
