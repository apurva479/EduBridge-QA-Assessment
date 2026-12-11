import json
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs

import pytest
from playwright.sync_api import Playwright
from pydantic import ValidationError

from api.models import SITE
from api.moodle import Moodle, MoodleError
from utils.settings import Credentials

pytestmark = [pytest.mark.api, pytest.mark.local]


class MoodleStub(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        form = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        operation = form.get("wsfunction", [""])[0]
        token = form.get("wstoken", [""])[0]
        payload: object
        if self.path == "/login/token.php":
            payload = (
                {"token": "fixture-token"}
                if form.get("username") == ["fixture-user"]
                else {"errorcode": "invalidlogin"}
            )
        elif token != "fixture-token":
            payload = {
                "exception": "webservice_access_exception",
                "errorcode": "invalidtoken",
            }
        elif operation == "malformed":
            payload = {"username": "fixture-user", "functions": [123]}
        elif operation == "core_webservice_get_site_info":
            payload = {"username": "fixture-user", "functions": [{"name": operation}]}
        else:
            payload = {
                "exception": "webservice_access_exception",
                "errorcode": "accessexception",
            }
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode())


@pytest.fixture
def stub(playwright: Playwright) -> Iterator[Moodle]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), MoodleStub)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    context = playwright.request.new_context(
        base_url=f"http://127.0.0.1:{server.server_port}"
    )
    try:
        yield Moodle(context)
    finally:
        context.dispose()
        server.shutdown()
        server.server_close()
        thread.join()


def test_wire_token_and_site_contract(stub: Moodle) -> None:
    token = stub.authenticate(Credentials("fixture-user", "stub-value"), "fixture")
    info = Moodle(stub.request, token).call("core_webservice_get_site_info", SITE)
    assert info.username == "fixture-user"
    assert info.functions[0].name == "core_webservice_get_site_info"


def test_wire_http_200_is_a_typed_error(stub: Moodle) -> None:
    with pytest.raises(MoodleError) as result:
        stub.call("core_webservice_get_site_info", SITE)
    assert (result.value.status, result.value.code) == (200, "invalidtoken")


def test_wire_schema_rejects_invalid_response(stub: Moodle) -> None:
    with pytest.raises(ValidationError):
        Moodle(stub.request, "fixture-token").call("malformed", SITE)
