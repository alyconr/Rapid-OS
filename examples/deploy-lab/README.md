# Deploy Lab — A standard-library HTTP service

Accompanies the tutorial [Prepare a Deployment](../../docs/tutorials/deploy-lab.md).

## Contents

- `starter/`: `app.py`, an HTTP service built with `http.server`. It answers `GET /hello?name=` and `GET /health`, and listens on `PORT` (8000 by default). `requirements.txt` lists no dependencies. There is no deployment yet.
- `solution/`: the same service with the `Dockerfile` that `rapid deploy scaffold` generated for a Cloud Run plan, its markers filled in, and `docs/DEPLOYMENT.md`.

The pipeline (`.github/workflows/rapid-deploy.yml`) is not kept here. `rapid deploy scaffold` generates it during the lab with the action versions current in your Rapid OS, so a copy here would go stale.

Nothing in this lab deploys: Rapid OS generates and verifies the files, and the pipeline or you deploy after the merge.

## Running the tests

```bash
python -m unittest discover -s examples/deploy-lab/starter/tests -t examples/deploy-lab/starter
python -m unittest discover -s examples/deploy-lab/solution/tests -t examples/deploy-lab/solution
```
