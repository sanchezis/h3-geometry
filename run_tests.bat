@echo off
rem Runs the project tests with Poetry.
rem Usage: run_tests.bat [args]   e.g. run_tests.bat tests/test_integration.py -v

poetry run pytest tests/ %*
