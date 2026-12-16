# Python Peer Messenger

A Computer Networks coursework project with a Python terminal client and a Redis-backed HTTP directory. The directory maps peer names to addresses. Clients use UDP to request a connection, TCP for text, and UDP with per-pixel acknowledgements for images.

![Two peer clients register or look up addresses through the directory and exchange TCP text and UDP images directly](docs/peer-architecture.png)

## Start the directory and clients

Run a dedicated, empty Redis instance on `127.0.0.1:6379`. The directory's shutdown code clears its configured Redis database. Keep this classroom demo on an isolated local network.

```bash
python -m pip install -r requirements.txt
python server.py
```

Open two more terminals and run `python peer.py` in each. Use different names and unused ports, such as Alice on 5101 and Bob on 5102, with `127.0.0.1` for a same-computer trial. Choose `n` on Bob's terminal to wait for an invitation, then `y` on Alice's terminal to look up Bob and request a connection. The client prompts for `img` and a local file path for image transfer. The image code expects RGB pixel data.

| Directory operation | Response |
| --- | --- |
| `POST /register` | Reserves a name for an address |
| `GET /peers` | Returns the current names |
| `GET /peer/<name>` | Returns the address of one peer |

## How image packets become pixels

```mermaid
sequenceDiagram
    participant Sender
    participant Receiver
    Sender->>Receiver: 7 bytes of UDP payload for pixel i
    Note over Receiver: Store the RGB bytes at column i % width and row floor(i / width)
    Receiver-->>Sender: 4-byte acknowledgment carrying i
    Sender->>Receiver: Send pixel i + 1
```

The sender resizes the input to the fixed image dimensions. Each packet starts with a four-byte pixel index in network byte order, followed by one byte each for red, green and blue. The sender waits up to one second for the acknowledgement and retries the current pixel if it times out. A matching acknowledgement advances the sender by one pixel. The receiver uses the acknowledged index to reconstruct row-major order. This stop-and-wait design makes progression easy to trace and adds a round trip per pixel. [Image transfer functions](peer.py)

## Captured program output

![Recorded registration, peer lookup, received text and acknowledgment from the program](docs/terminal-session.png)

The transcript comes from a local verification run using the directory handler and peer message functions. The directory used an in-memory stand-in for Redis. The run checked TCP text with `ACK` and tested UDP image transfer separately over real loopback sockets.

The receiver reconstructed the **256 × 256** test image below. A pixel-by-pixel check matched all **65,536** pixels. Each image packet in this exercise carries a pixel index and three RGB bytes, and the sender waits for the matching acknowledgement.

![RGB test image reconstructed by the program's UDP receiver](docs/received-image.png)

[Terminal client](peer.py) · [HTTP directory](server.py)
