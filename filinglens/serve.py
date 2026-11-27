"""Direct-TLS deployment entrypoint and certificate-verified container liveness."""

import argparse
import http.client
import json
import os
from pathlib import Path
import socket
import ssl
import sys
from urllib.parse import urlsplit

from .deployment import Deployment, DeploymentError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=["run", "health"], default="run")
    parser.add_argument("--host", choices=["127.0.0.1", "0.0.0.0"], default="0.0.0.0")
    args = parser.parse_args()
    deployment = Deployment.environment()
    if not deployment.production:
        raise DeploymentError("PRODUCTION_PROFILE_REQUIRED")
    port = int(os.environ.get("FILINGLENS_APP_PORT", "8443"))
    if not 1 <= port <= 65535:
        raise DeploymentError("INVALID_LISTEN_PORT")
    if args.command == "health":
        origin = urlsplit(deployment.public_url)
        context = ssl.create_default_context(cafile=os.environ.get("FILINGLENS_APP_CA_FILE"))
        with socket.create_connection(("127.0.0.1", port), timeout=3) as raw:
            with context.wrap_socket(raw, server_hostname=origin.hostname) as tls:
                connection = http.client.HTTPConnection(origin.netloc, timeout=3)
                connection.sock = tls
                connection.request("GET", "/health/live", headers={"Host": origin.netloc})
                response = connection.getresponse()
                if response.status != 200 or json.loads(response.read()) != {"status": "alive"}:
                    raise DeploymentError("LIVENESS_FAILED")
        print(json.dumps({"status": "alive", "tls_verified": True}))
        return
    certificate = Path(os.environ.get("FILINGLENS_TLS_CERT_FILE", ""))
    key = Path(os.environ.get("FILINGLENS_TLS_KEY_FILE", ""))
    if not certificate.is_file() or not key.is_file():
        raise DeploymentError("EXPLICIT_TLS_CERTIFICATE_AND_KEY_REQUIRED")
    import uvicorn
    from .app import create_app
    application = create_app()
    uvicorn.run(application, host=args.host, port=port, ssl_certfile=str(certificate), ssl_keyfile=str(key),
        proxy_headers=False, server_header=False, access_log=False, limit_concurrency=50,
        backlog=128, timeout_keep_alive=5, timeout_graceful_shutdown=30)


if __name__ == "__main__":
    try:
        main()
    except DeploymentError as error:
        print(json.dumps({"error_code": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    except Exception as error:
        print(json.dumps({"error_code": "SERVER_COMMAND_FAILED", "category": type(error).__name__}), file=sys.stderr)
        raise SystemExit(1)
