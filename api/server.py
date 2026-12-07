import json

from mangum import Mangum
from mangum.exceptions import LifespanFailure
from app.app_factory import create_app, create_display_app
from app.readiness import readiness_payload

# Lambdaで動かすなら "lambda" モードが適切です（S3からのデータ取得等が有効になるため）
app = create_app("lambda")

# これが必要です。Dockerfileの CMD [ "server.handler" ] はここを見ています。
_transit_handler = Mangum(app, lifespan="on")
_display_handler = Mangum(create_display_app())


def handler(event, context):
    # Choose the lifespan BEFORE Mangum invokes startup. Parallel Function URL
    # calls may land on fresh environments without the search's warm runtime.
    # Match the paths/method fields Mangum uses for HTTP API v2 / REST API v1.
    request_context = event.get('requestContext', {})
    if event.get('version') == '2.0':
        http = request_context.get('http', {})
        method, path = http.get('method'), http.get('path')
    else:
        method, path = event.get('httpMethod'), event.get('path')
    if method == 'GET' and path in {
        '/display/walk-geometry', '/display/walk-facilities',
    }:
        return _display_handler(event, context)
    try:
        return _transit_handler(event, context)
    except LifespanFailure:
        if method != "GET" or path not in {"/healthz", "/warmup"}:
            raise
        # Tokyo startup already logged the original traceback and retained the
        # failure. Return the readiness contract without exposing that traceback.
        status, body = readiness_payload(app.state, warmup=path == "/warmup", failed=True)
        return {
            "statusCode": status,
            "headers": {"content-type": "application/json", "cache-control": "no-store"},
            "body": json.dumps(body),
            "isBase64Encoded": False,
        }
