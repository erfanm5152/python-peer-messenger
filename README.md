# Python Peer Messenger

A Computer Networks exercise with a Redis-backed peer directory and two Python peers. Peers use TCP for text and UDP for image transfer. The HTTP directory introduces peers; messages and images travel between the clients.

Start Redis on `127.0.0.1:6379`. Install the dependencies and start the directory from the repository root.

```powershell
python -m pip install -r requirements.txt
python server.py
```

In two more terminals run `python peer.py`. Give the terminals different names and unused local ports, and enter `127.0.0.1` as their address for a same-computer demo. The peer code looks up the directory at `http://localhost:8000`.
