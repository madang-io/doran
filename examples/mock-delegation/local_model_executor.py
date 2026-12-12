"""Use a local chat-completion server for the one-task loopback example."""

import argparse
from http.client import HTTPConnection, HTTPException
import json

from fake_executor import ModelError, log, serve_once


MAX_REPLY_BYTES = 1024 * 1024


def summarize_locally(text, request_id, *, port, model, io_timeout):
    log("model_called", request_id)
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": (
                "Summarize the main event in one sentence using only facts from the passage. "
                "Keep each date with its original event. Do not combine separate events. "
                "Return only the summary."
            )},
            {"role": "user", "content": text},
        ],
        "temperature": 0,
        "max_tokens": 96,
        "stream": False,
    }).encode("utf-8")
    # Explicit numeric loopback: no proxy, no redirects, no remote fallback.
    connection = HTTPConnection("127.0.0.1", port, timeout=io_timeout)
    try:
        connection.request("POST", "/v1/chat/completions", body=payload,
                           headers={"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise ModelError("local model returned an HTTP error")
        raw = response.read(MAX_REPLY_BYTES + 1)
        if len(raw) > MAX_REPLY_BYTES:
            raise ModelError("local model response exceeded the example's read limit")
        choice = json.loads(raw)["choices"][0]
        if choice.get("finish_reason") != "stop":
            raise ModelError("local model did not finish the summary")
        content = choice["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ModelError("local model did not return summary text")
        return content.strip()
    except (HTTPException, OSError, KeyError, IndexError, TypeError, ValueError,
            AttributeError, RecursionError) as error:
        raise ModelError("local model response unavailable") from error
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-port", type=int, default=8080)
    parser.add_argument("--model", required=True, help="model name advertised by the local server")
    parser.add_argument("--model-io-timeout", type=int, default=30, metavar="SECONDS")
    args = parser.parse_args()
    if not 1 <= args.model_port <= 65535 or not 1 <= args.model_io_timeout <= 60:
        parser.error("expected a valid model port and an I/O timeout from 1 to 60 seconds")
    if not args.model.strip():
        parser.error("--model cannot be empty")
    serve_once(lambda text, request_id: summarize_locally(
        text, request_id, port=args.model_port, model=args.model,
        io_timeout=args.model_io_timeout,
    ))


if __name__ == "__main__":
    main()
