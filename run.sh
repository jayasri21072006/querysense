#!/bin/bash

# FAANG-Spec Cluster Launcher
# Spawns 3 parallel workers running the Uvicorn ASGI loop inside a Gunicorn supervisor

exec gunicorn main:app \
    --workers 3 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:$PORT \
    --timeout 60 \
    --keep-alive 5 \
    --log-level info