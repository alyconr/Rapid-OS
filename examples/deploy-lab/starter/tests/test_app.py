import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen

from app import Handler, route


class RouteTests(unittest.TestCase):
    def test_health_answers_ok(self):
        self.assertEqual(route("/health"), (200, {"status": "ok"}))

    def test_hello_greets_by_name(self):
        self.assertEqual(route("/hello?name=Ada"), (200, {"message": "Hello, Ada!"}))

    def test_hello_without_a_name_greets_the_world(self):
        self.assertEqual(route("/hello"), (200, {"message": "Hello, world!"}))

    def test_unknown_path_is_not_found(self):
        self.assertEqual(route("/nope")[0], 404)


class ServerTests(unittest.TestCase):
    def test_the_server_answers_health_over_http(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{server.server_port}/health", timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(json.loads(response.read()), {"status": "ok"})
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
