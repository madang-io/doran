"""Route one fixed synthetic task to one of several local mock peers."""

import json
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "implementations" / "python"))
from requester import exchange
from transport import receive_messages, send_message


HOST = "127.0.0.1"
TIMEOUT = 5
SAMPLE = "The library opens on Friday."
RESULTS = {
    "summarize": {"text": "Friday opening"},
    "translate": {"text": "La bibliothèque ouvre vendredi."},
    "analyze": {"words": 5},
}


@dataclass(frozen=True)
class Peer:
    name: str
    capability: str
    allowed: bool = True
    drop_reply: bool = False


PEERS = (Peer("A", "summarize"), Peer("B", "translate"), Peer("C", "analyze"))


@contextmanager
def loopback():
    """Close the listener as soon as the two local endpoints are paired."""
    with ExitStack() as stack:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.settimeout(TIMEOUT)
            listener.bind((HOST, 0))
            listener.listen(1)
            client = stack.enter_context(socket.create_connection(listener.getsockname(), TIMEOUT))
            server, address = listener.accept()
            stack.enter_context(server)
            if address != client.getsockname():
                raise ConnectionError("Unexpected loopback connection")
            server.settimeout(TIMEOUT)
        yield client, server


def serve(conn, peer):
    """Return the messages observed by this mock so tests can check delivery."""
    received = []
    with conn:
        for request in receive_messages(conn):
            received.append(request)
            request_id = request.get("requestId")
            if not isinstance(request_id, str) or not request_id:
                continue
            if request.get("type") == "capabilities.request":
                send_message(conn, {"type": "capabilities.response", "requestId": request_id,
                                    "capabilities": [peer.capability]})
                continue
            if request.get("type") != "task.request" or not peer.allowed:
                continue
            task = request.get("capability")
            data = request.get("input")
            if not isinstance(task, str) or not isinstance(data, dict):
                continue
            response = {"type": "task.response", "requestId": request_id}
            if task != peer.capability:
                response.update(status="rejected", error={"code": "unsupported_capability"})
            elif data.get("text") == SAMPLE:
                response.update(status="succeeded", result=RESULTS[task])
                if peer.drop_reply:
                    break
            else:
                continue
            send_message(conn, response)
            break
    return received


class Channel:
    def __init__(self, connection):
        self.connection = connection
        self.current = None
        self.replies = receive_messages(connection, scope=lambda: self.current)

    def ask(self, message):
        self.current = message["requestId"]
        return exchange(self.connection, self.replies, message)


def route(channels, capability):
    selected = None
    for peer, channel in channels:
        reply = channel.ask({"type": "capabilities.request", "requestId": "q-01"})
        if selected is None and peer.allowed and capability in reply["capabilities"]:
            selected = peer, channel
    if selected is None:
        return {"outcome": "no_eligible_peer"}

    peer, channel = selected
    data = {"text": SAMPLE}
    if capability == "translate":
        data["targetLanguage"] = "fr"
    try:
        reply = channel.ask({"type": "task.request", "requestId": "t-01",
                             "capability": capability, "input": data})
    except (OSError, ValueError):
        # The chosen peer may have finished. Do not repeat the task elsewhere.
        return {"peer": peer.name, "outcome": "unconfirmed"}
    return {"peer": peer.name, "outcome": reply["status"], "reply": reply}


def experiment(capability, peers=PEERS):
    if len({peer.name for peer in peers}) != len(peers):
        raise ValueError("Peer names must be unique")
    workers = {}
    channels = []
    # Close all clients before joining workers so unselected peers see EOF.
    with ExitStack() as sockets, ThreadPoolExecutor(max_workers=max(1, len(peers))) as pool:
        with ExitStack() as clients:
            for peer in peers:
                client, server = sockets.enter_context(loopback())
                clients.callback(client.close)
                workers[peer.name] = pool.submit(serve, server, peer)
                channels.append((peer, Channel(client)))
            result = route(channels, capability)
    return result, {name: worker.result() for name, worker in workers.items()}


if __name__ == "__main__":
    for task in (*RESULTS, "archive"):
        result, _ = experiment(task)
        print(json.dumps({"capability": task, **result}, ensure_ascii=False))
