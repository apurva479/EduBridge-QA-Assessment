"""Local stateful REST double for a Newman wiring check."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import ClassVar
from urllib.parse import parse_qs


class Handler(BaseHTTPRequestHandler):
    courses: ClassVar[dict[int, dict[str, str | int]]] = {}

    def do_POST(self) -> None:
        data = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        operation = data.get("wsfunction", [""])[0]
        result: object
        if self.path == "/login/token.php" and data.get("username") == [
            "fixture-admin"
        ]:
            result = {"token": "stub-token"}
        elif data.get("wstoken") != ["stub-token"]:
            result = {"errorcode": "invalidtoken"}
        elif operation == "core_webservice_get_site_info":
            result = {
                "username": "fixture-admin",
                "functions": [{"name": "core_course_create_courses"}],
            }
        elif operation == "core_course_create_courses":
            created: dict[str, str | int] = {
                "id": 72,
                "shortname": data["courses[0][shortname]"][0],
            }
            self.courses[72] = created
            result = [created]
        elif operation == "core_course_get_courses_by_field":
            course = self.courses.get(int(data["value"][0]))
            result = {"courses": [course] if course else []}
        elif operation == "core_course_get_contents":
            result = [{"id": 5, "name": "General", "modules": []}]
        elif operation == "core_course_delete_courses":
            del self.courses[int(data["courseids[0]"][0])]
            result = None
        else:
            result = {"errorcode": "accessexception"}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    with HTTPServer(("127.0.0.1", parser.parse_args().port), Handler) as server:
        print(f"Newman stub listening on {server.server_port}", flush=True)
        server.serve_forever()
