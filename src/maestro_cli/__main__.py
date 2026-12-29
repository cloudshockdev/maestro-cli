"""Allow running via `python -m maestro_cli`."""

from maestro_cli.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
