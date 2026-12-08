# Deployment

How to run Text-to-MQL with Podman, and without containers. The stack is three containers: the API (built from `Containerfile`), MongoDB, and Redis (the schema cache).

## Prerequisites

- Podman 4+ (rootless is fine).
- A compose provider. `podman compose` is a thin wrapper that runs an installed provider, for example `podman-compose` (`sudo apt install podman-compose` or `pip install podman-compose`) or the compose plugin.
- `curl` on the host (used by `deploy.sh` to wait for the API).
- An Anthropic API key.

## Configure

```bash
cp env.example .env
```

Edit `.env`. Compose refuses to start unless these are set:

| Variable | Meaning |
|---|---|
| `ANTHROPIC_API_KEY` | LLM key |
| `API_KEY` | Secret that clients send as `X-API-Key` |
| `MONGO_ROOT_PASSWORD` | Password of the MongoDB root user created on first start |

Optional for compose: `MONGO_ROOT_USERNAME` (default `admin`), `DATABASE_NAME` (default `text_to_mql_db`), `API_PORT` (host port, default `8000`), `LLM_PROVIDER`, `LLM_MODEL`, `LOG_LEVEL`, `CORS_ALLOWED_ORIGINS`. The full variable list is in the [README](../README.md#configuration).

The compose file builds `MONGODB_URI` itself from the Mongo variables, so the `MONGODB_URI` in `.env` is ignored by the containers. Use a password without URL-special characters (`@ : / ? # %`), or the generated URI will break.

Note that `MONGO_ROOT_PASSWORD` only takes effect when the MongoDB volume is first created. Changing it later in `.env` does not change the password inside an existing database.

## Run with `deploy.sh`

```bash
./deploy.sh            # same as: ./deploy.sh up
```

| Command | What it does |
|---|---|
| `up` (default) | Checks `podman` and `.env` (the three required variables must be non-empty; values are never printed), builds the image, starts everything, waits up to 2 minutes for `/health` |
| `down` | Stops and removes the containers. Data volumes are kept |
| `logs` | Follows the logs of all services |
| `status` | Shows container status |
| `reset` | Stops the stack and deletes all volumes. Asks you to type `delete` first |

`up` never deletes data. Only `reset` does.

When it is up, the API is at `http://localhost:8000` (or your `API_PORT`), docs at `/docs`.

## Raw `podman compose` equivalents

```bash
podman compose -f compose.yaml up --build -d     # build and start
podman compose -f compose.yaml ps                # status
podman compose -f compose.yaml logs -f           # logs (add a service name to filter)
podman compose -f compose.yaml down              # stop, keep data
podman compose -f compose.yaml down -v           # stop and DELETE volumes
podman compose -f compose.yaml config            # print the resolved file (checks required variables)
```

Service names: `mongodb`, `redis`, `text-to-mql`.

## Data and persistence

Named volumes hold all state:

| Volume | Holds |
|---|---|
| `mongodb_data` | MongoDB data |
| `redis_data` | Redis data (schema cache; safe to lose) |
| `app_logs` | Application log files (`/app/logs`) |

Podman prefixes volume names with the project (directory) name; list them with `podman volume ls`. `down` keeps them. `down -v` and `./deploy.sh reset` remove them, which permanently deletes the database.

`mongo-init.js` runs only when MongoDB starts with an empty data volume; it creates indexes on `bank_failures`. To load the demo dataset into the stack, see [demo/README.md](../demo/README.md).

Logs are named volumes rather than host folders because rootless Podman maps user IDs, which makes host bind mounts unwritable for the container's non-root `app` user. Read them with `podman compose -f compose.yaml logs text-to-mql` (console output) or `podman volume inspect` to find the volume's path.

## Health checks

Compose defines a health check for every service, and the API waits for MongoDB and Redis to be healthy before it starts.

- MongoDB: `mongosh` ping.
- Redis: `redis-cli ping`.
- API: a Python one-liner calling `/health` (the image has no `curl`; the check lives in `compose.yaml` because Podman's OCI image format does not keep a `HEALTHCHECK` from the Containerfile).

Check by hand:

```bash
podman ps                                   # shows health state
curl -s http://localhost:8000/health
```

`/health` reports `degraded` (still HTTP 200, so the container stays healthy) if a dependency is down; read the `connections` object.

## Only the app image, external MongoDB (for example Atlas)

```bash
podman build -t texttomql -f Containerfile .

podman run -d --name text-to-mql -p 8000:8000 \
  -e MONGODB_URI='mongodb+srv://user:pass@cluster.example.mongodb.net/' \
  -e DATABASE_NAME=mydb \
  -e ANTHROPIC_API_KEY=... \
  -e API_KEY=... \
  -e REDIS_ENABLED=false \
  localhost/texttomql
```

With `REDIS_ENABLED=false` the schema cache lives in process memory and is lost on restart. To use an external Redis instead, set `REDIS_HOST`, `REDIS_PORT` and, if needed, `REDIS_PASSWORD`. Use a read-only database user, and add the host's IP to Atlas's network allowlist. Avoid putting secrets on the command line in shared environments; use `--env-file` or Podman secrets instead.

## Updating

```bash
git pull
./deploy.sh up        # rebuilds the image and recreates changed containers; data is kept
```

The `Containerfile` installs dependencies from `uv.lock`, so rebuilds are reproducible. To pick up new base-image patches, rebuild without cache: `podman compose -f compose.yaml build --no-cache`.

## Security checklist

- Set a long random `API_KEY` (for example `openssl rand -hex 32`) and keep `API_AUTH_DISABLED` unset or `false`. Rotate by changing `.env` and running `./deploy.sh up`; tell clients the new key.
- Keep `.env` out of version control and readable only by you (`chmod 600 .env`). The image build ignores it.
- Do not publish MongoDB or Redis. The compose file does not; the API reaches them over the private compose network. If you must debug with a client on the host, uncomment the `ports` lines for MongoDB (bound to `127.0.0.1`) and re-comment them afterwards.
- Set `CORS_ALLOWED_ORIGINS` to the exact origins of your front end, or leave it empty if only servers call the API.
- Put a TLS-terminating reverse proxy in front of the API if it is reachable beyond your machine; the API itself serves plain HTTP. To restrict the host binding, set the port mapping to `127.0.0.1:8000:8000` in `compose.yaml`.
- For anything real, give the application a MongoDB user with read-only access rather than the root user. The query safety checks are a second line of defence, not the first. See the safety model in the [README](../README.md#safety-model).
- Rotating `ANTHROPIC_API_KEY`: edit `.env` and run `./deploy.sh up`.
- The containers run as a non-root user (`app`).

## Without containers

```bash
uv sync --no-dev
cp env.example .env       # set MONGODB_URI, DATABASE_NAME, ANTHROPIC_API_KEY, API_KEY
uv run python api_server.py --host 127.0.0.1 --port 8000
```

Redis is optional: start one locally, or set `REDIS_ENABLED=false`. If Redis is enabled but unreachable, the server logs a warning and uses an in-memory cache. Run the process under a supervisor such as systemd for anything long-lived.

## Troubleshooting

- `variable is not set` / `set MONGO_ROOT_PASSWORD in .env` from compose: a required variable is missing from `.env`.
- API container restarts at once: check `podman compose -f compose.yaml logs text-to-mql`. A missing `API_KEY` makes the server exit on purpose.
- Authentication failed against MongoDB after changing `MONGO_ROOT_PASSWORD`: the old password is stored in the `mongodb_data` volume. Either restore the old password or run `./deploy.sh reset` (deletes the data).
- Short image names: images in `compose.yaml` are fully qualified (`docker.io/library/...`) so Podman does not prompt for a registry.
