from http.client import HTTPConnection
from threading import Thread

from virundhombal.api.local_server import server


def test_static_allowlist():
    with server(0) as http:
        worker = Thread(target=http.serve_forever, daemon=True)
        worker.start()
        try:
            for route, mime in [
                ("/", "text/html"),
                ("/style.css", "text/css"),
                ("/js/app.js?v=1", "text/javascript"),
                ("/api/v1/health", "application/json"),
                ("/.env", None),
                ("/.git/config", None),
                ("/../README.md", None),
                ("/%2e%2e/.env", None),
                ("/src/virundhombal/api/router.py", None),
                ("/js/../config.js", None),
                ("/reference/Virundhombal_Demo.html", None),
            ]:
                conn = HTTPConnection("127.0.0.1", http.server_port, timeout=5)
                conn.request("GET", route)
                response = conn.getresponse()
                assert response.status == (200 if mime else 404)
                assert response.getheader("Content-Type").startswith(
                    mime or "application/json"
                )
                response.read()
                conn.close()
        finally:
            http.shutdown()
            worker.join()
