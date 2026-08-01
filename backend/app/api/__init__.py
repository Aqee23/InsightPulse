"""Interface (delivery) layer.

FastAPI routers, request/response schemas, and HTTP dependencies live here.
This is the OUTERMOST layer: it depends on the application layer to do work and
knows about HTTP. Nothing in `domain` or `application` imports from here.
"""
