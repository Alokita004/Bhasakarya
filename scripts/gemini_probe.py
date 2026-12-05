"""Credentials, timing and sanitized errors for the standalone P008.1 probes."""

import argparse
import asyncio
import logging
import os
from pathlib import Path
import re
from time import perf_counter

from dotenv import dotenv_values
from google import genai
from google.genai import errors, types
import httpx
from websockets.exceptions import ConnectionClosed, InvalidStatus

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = "gemini-4-live"
DEVELOPER_API = "https://generativelanguage.googleapis.com"


class ProbeFailure(Exception):
    """A fixed, safe diagnostic suitable for the terminal."""


def parser(description):
    arguments = argparse.ArgumentParser(description=description)
    arguments.add_argument("--model", help="Override GEMINI_MODEL for this probe.")
    return arguments


def elapsed(start):
    return f"{(perf_counter() - start) * 1000:.0f} ms"


def live_config(**options):
    return types.LiveConnectConfig(response_modalities=[types.Modality.AUDIO], **options)


def http_failure(code, status="", message=""):
    # Compare provider details locally and emit only fixed diagnostic text.
    message = (message or "").casefold()
    if "api_key_invalid" in message or "api key not valid" in message:
        return f"HTTP {code}: API key rejected"
    if code == 402 or "billing" in message or "paid tier" in message:
        return f"HTTP {code}: billing or project tier rejected the request"
    if code in (400, 401, 403):
        return f"HTTP {code}: authentication, project access, or configuration rejected"
    if code == 404:
        return "HTTP 404: resource or model unavailable"
    if code == 429 or status == "RESOURCE_EXHAUSTED":
        return f"HTTP {code}: quota or rate limit rejected the request"
    return f"HTTP {code}: API request failed" if isinstance(code, int) else "API request failed"


async def execute(probe, args, key, model):
    options = types.HttpOptions(
        base_url=DEVELOPER_API, api_version="v1beta",
        retry_options=types.HttpRetryOptions(attempts=1),
    )
    # Explicitly select the Developer API even if the host has Vertex AI configured.
    with genai.Client(api_key=key, vertexai=False, http_options=options) as client:
        async with client.aio as session_client:
            await asyncio.wait_for(probe(session_client, model, args), timeout=40)


def run(probe, args):
    logging.disable(logging.CRITICAL)
    values = dotenv_values(ROOT / ".env", interpolate=False)
    key = (os.getenv("GEMINI_API_KEY") or values.get("GEMINI_API_KEY") or "").strip()
    if not key or key.casefold().startswith(("your_", "replace_", "paste_")):
        print("BLOCKED: GEMINI_API_KEY is empty or a placeholder in the root .env/process environment.")
        return 2
    model = args.model or os.getenv("GEMINI_MODEL") or values.get("GEMINI_MODEL") or DEFAULT_MODEL
    model = model.removeprefix("models/")
    if not re.fullmatch(r"gemini-[a-z0-9][a-z0-9.-]{0,79}", model) or key in model:
        print("FAILED: configure a Gemini model identifier using GEMINI_MODEL or --model.")
        return 1
    print(f"Google Gen AI SDK {genai.__version__}; model: {model}; Developer API v1beta", flush=True)
    try:
        asyncio.run(execute(probe, args, key, model))
    except ProbeFailure as error:
        print(f"FAILED: {error}")
    except errors.APIError as error:
        print(f"FAILED: {http_failure(error.code, error.status, error.message)}")
    except InvalidStatus as error:
        print(f"FAILED: WebSocket upgrade: {http_failure(error.response.status_code)}")
    except ConnectionClosed as error:
        code = error.rcvd.code if error.rcvd else 1006
        print(f"FAILED: Live session closed (WebSocket {code}).")
    except TimeoutError:
        print("FAILED: probe exceeded its 40-second deadline.")
    except (httpx.TransportError, OSError):
        print("FAILED: network or local file operation failed.")
    except Exception as error:
        # Exception text from SDK and transport layers may contain credential-bearing URLs.
        print(f"FAILED: unexpected {type(error).__name__}; diagnostic details withheld.")
    else:
        return 0
    return 1
