# Deploying roshan-baaz-mcp

`roshan-baaz-mcp` is a small, stateless Python process. It reads all
configuration from the environment, so it deploys cleanly as a container and
scales horizontally. For network access, run it with an HTTP transport:

```bash
python -m roshan_baaz_mcp --transport streamable-http --host 0.0.0.0 --port 8000
```

This directory contains three ways to deploy it.

## 1. Docker / Compose

From the repo root:

```bash
docker build -t roshan-baaz-mcp:latest .
docker compose up            # two instances (see ../docker-compose.yml)
```

## 2. Kubernetes (raw manifests)

[`kubernetes/`](./kubernetes) holds plain manifests plus a Kustomization:

```bash
# Put real tokens in a Secret first (do NOT commit real values):
cp kubernetes/secret.example.yaml kubernetes/secret.yaml
$EDITOR kubernetes/secret.yaml

kubectl apply -k kubernetes/
```

Included: `namespace`, `configmap`, `secret.example`, `deployment`, `service`,
`ingress`, `hpa`, and `kustomization`.

## 3. Helm

[`helm/roshan-baaz-mcp/`](./helm/roshan-baaz-mcp) is a self-contained chart:

```bash
helm install baaz-mcp ./helm/roshan-baaz-mcp \
  --set-string secrets.ROSHAN_BAAZ_TOKEN=your-secret-token \
  --set-string env.ROSHAN_BAAZ_BASE_URL=https://baaz.roshan-ai.ir
```

Toggle autoscaling and ingress via `values.yaml`.

## 4. Terraform

[`terraform/`](./terraform) shows how to template the Kubernetes Deployment +
Secret with a typed `instances` map so each named Baaz instance gets its own
base URL and (sensitive) token:

```bash
cd terraform
terraform init
terraform apply
```

## Configuration

Every deployment configures the server through the same environment variables as
the CLI (see the top-level [README](../README.md)):

- Shorthand: `ROSHAN_BAAZ_BASE_URL`, `ROSHAN_BAAZ_TOKEN`.
- Nested / multi-instance: `ROSHAN_BAAZ__INSTANCES__<NAME>__BASE_URL`,
  `ROSHAN_BAAZ__INSTANCES__<NAME>__TOKEN`, `ROSHAN_BAAZ__DEFAULT_INSTANCE`.

Keep tokens in Secrets (Kubernetes/Helm) or a secret manager (Terraform) — never
in ConfigMaps or version control.

## Scaling notes

- The process is stateless; run multiple replicas freely.
- One process can front many Baaz instances — add more
  `ROSHAN_BAAZ__INSTANCES__<NAME>__*` variables, no code change.
- Baaz rate-limits to ~100 req/min per deployment; the HPA manifests scale on
  CPU so bursty load spreads across replicas. Back off on HTTP 429.
