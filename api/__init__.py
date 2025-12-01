"""
API package exposing model inference endpoints.

This package contains a FastAPI application that loads trained policy
and win probability models and exposes them via a REST interface.  The
API accepts board states and returns move recommendations and win
probabilities, making it easy to integrate the machine-learning models
into the Connect Four platform.

The FastAPI app is defined in :mod:`api.main`.  It can be run locally
using Uvicorn::

    uvicorn api.main:app --reload

Assuming the model artefacts are present in the configured locations.
"""
