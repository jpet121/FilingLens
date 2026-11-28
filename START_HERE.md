# Start FilingLens locally

This demo runs on your Windows computer. It uses fictional historical data.
No live provider or paid inference service is connected.
Use [DEPLOYMENT.md](DEPLOYMENT.md) to configure your own operator instance.

## Prerequisites

Install Python 3.14 and Chrome or Edge.
Allow the first setup to download the pinned Python packages, PostgreSQL binaries and MiniLM assets.
Use an account that can run local programs and protect its private files.
Keep ports 55433 and 8843 available, or select different ports as shown below.

## Setup

1. Download **Code → Download ZIP** from the repository.
2. Extract the archive to a local directory.
3. Open PowerShell in the directory that contains `scripts` and `README.md`.
4. Verify the frozen source artifacts:

   ```powershell
   python scripts/verify_frozen.py
   ```

   Expect seven unchanged files and no failures.
5. Create the private local runtime:

   ```powershell
   python scripts/dev.py setup
   ```

   Setup creates `.runtime`, starts local PostgreSQL and prepares the demo sources.
   It generates distinct passwords and keys. It verifies the downloaded PostgreSQL and model hashes.
6. Start the application:

   ```powershell
   python scripts/dev.py run
   ```

7. Open **https://127.0.0.1:8843** in Chrome or Edge.
8. Compare the local development certificate with `.runtime/tls/server.crt`.
   Accept the browser exception only after the certificate matches.
9. Read the generated password for `analyst` in `.runtime/data/credentials.json`.
10. Sign in as `analyst`.

Never upload `.runtime`, passwords, keys, backups or browser profiles to GitHub.
Do not use a shared firm's database for setup or tests.

## Choose an account

| User | Purpose |
| --- | --- |
| `analyst`, `analyst2` through `analyst5` | Research Alder and Alpine. Create and submit briefs. |
| `supervisor`, `supervisor2` | Research and review another user's submitted brief within scope |
| `outsider` | Research Cedar only. Demonstrate the separate issuer scope. |
| `operator` | Inspect jobs, eligible retries and synthesis stops |
| `compliance` | Inspect source policy and audit information |
| `owner` | Inspect restoration gates and required evidence |

Operational accounts have no research search boxes.
Use [DEMO.txt](DEMO.txt) for the short recording script.
Use **Demo guide** in the application for the longer workflow examples.

## Stop and restart

1. Press Ctrl+C in the PowerShell window to stop the web process.
2. Stop its local database:

   ```powershell
   python scripts/dev.py stop
   ```

3. Run `python scripts/dev.py run` to restart the database and application later.

Setup reuses verified assets and existing accounts when repeated.
The ignored `.local-runtime.json` file records a selected custom runtime for this checkout.
A fresh download uses `.runtime`.

## Use other ports or a private runtime directory

Options must precede the command. Use the same runtime directory in each command.

```powershell
python scripts/dev.py --runtime C:\FilingLensLocal --pg-port 55434 setup
python scripts/dev.py --runtime C:\FilingLensLocal --app-port 8844 run
```

Open **https://127.0.0.1:8844** for this example.
The setup driver targets Windows. Other hosts require the manual database procedure in [the runbook](docs/runbook.md).
That procedure does not establish full cross-platform verification.

## If a step fails

- If a port is busy, choose another port during setup. Do not stop an unrelated process.
- If a download hash fails, keep the error and check the download. Do not bypass verification.
- If sign-in fails, use the credentials file from the selected runtime.
- If research shows no supported answer, check the issuer, cutoff and source filters against [DEMO.txt](DEMO.txt).
- If a stop or rights restriction is active, follow [the runbook](docs/runbook.md). Do not remove its control files.

For a recording, run the readiness check against the running local application:

```powershell
python scripts/demo.py preflight
```

Preserve any failed result. Read [VERIFICATION.md](VERIFICATION.md) for the test evidence and remaining acceptance gates.
