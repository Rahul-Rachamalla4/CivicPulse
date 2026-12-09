"""One-command pipeline stub (Week 1).
Later this will call ingest -> validate -> build tables. For now it only proves
the environment works: prints a message and exits with code 0."""
import sys


def main() -> int:
    print(f"CivicPulse pipeline stub OK (Python {sys.version.split()[0]})")
    print("Next: ingest -> validate -> build SQL tables -> dashboard")
    return 0


if __name__ == "__main__":
    sys.exit(main())
