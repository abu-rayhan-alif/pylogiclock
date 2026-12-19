# CI Templates

## Pre-commit (local)

Use `.pre-commit-config.yaml` from repository root:

```bash
pip install pre-commit
pre-commit install
```

## GitHub PR check (scan + conflicts + optional verify)

```yaml
name: logiclock-pr-check
on: [pull_request]
jobs:
  logiclock:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install logiclock
        run: |
          python -m pip install --upgrade pip
          pip install "pylogiclock[verification]"
      - name: Scan repository
        run: logiclock --no-color scan . --format json
      - name: Rule conflicts (repo-wide)
        run: logiclock --no-color conflicts --root . --advanced --exclude tests
      - name: Validate examples (trusted)
        run: |
          logiclock --no-color validate \
            --trusted-code \
            --rules examples \
            --module examples/django_shop/shop/services/checkout.py
      - name: Contract verify sample (Z3 extra)
        run: |
          logiclock --no-color verify \
            --trusted-code \
            --module tests/fixtures/verification/withdraw.py \
            --function withdraw \
            --format json
```

For HTML artifacts, add a step:

```yaml
      - name: HTML validate report
        run: |
          logiclock validate --trusted-code --rules examples \
            --module examples/plain_python/services/feature_gate.py \
            --format html > logiclock-validate.html
      - uses: actions/upload-artifact@v4
        with:
          name: logiclock-reports
          path: logiclock-validate.html
```

## Monorepo / custom root

Point `--root` at the Python package tree when the repo root is not all Python:

```bash
logiclock conflicts --advanced --root services/api
```

## Release pipeline snippet

```yaml
name: release
on:
  workflow_dispatch:
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: |
          python -m pip install --upgrade pip
          pip install build twine
          python -m build
          python -m twine check dist/*
```