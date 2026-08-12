# Contributing to Multi-Agent Customer Support System

Thanks for your interest in contributing. This project is maintained by
Jahnavi Bollineni.

## Code of Conduct

This project follows the [Code of Conduct](CODE_OF_CONDUCT.md). By taking part,
you agree to uphold it.

## Getting started

1. Fork the repository and clone your fork
2. Create a branch: `git checkout -b feature/your-feature-name`
3. Set up your environment:

```bash
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

4. Make your changes
5. Commit, push, and open a pull request

## Before you open a pull request

Run the checks CI will run:

```bash
ruff check . && ruff format --check . && pytest
```

## Guidelines

- Formatting and linting are handled by `ruff` — configuration is in `pyproject.toml`
- Add tests for new behavior, and keep agent calls mocked so the suite stays free to run
- Update the README or ARCHITECTURE.md when you change behavior they describe
- Write clear commit messages that explain the why, not just the what

## Reporting bugs

Open an issue with:

- What happened and what you expected
- Steps to reproduce
- Your Python version and OS

## Suggesting features

Open an issue describing the use case and why it would be valuable. For anything
large, it's worth discussing in an issue before you start building.

## Security

Please don't open public issues for security problems — see [SECURITY.md](SECURITY.md).
