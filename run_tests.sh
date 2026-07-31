#!/usr/bin/env sh
# Runs the project tests with Poetry.
# Usage: ./run_tests.sh [args]   e.g. ./run_tests.sh tests/test_integration.py -v
set -e

poetry run pytest tests/ "$@"
