# Contributing to openreview-mcp

Thanks for your interest in contributing!

## Development Setup

1. Clone the repository and install dependencies:
   ```bash
   git clone https://github.com/<owner>/openreview-mcp.git
   cd openreview-mcp
   uv sync --all-extras
   ```

2. Create a `.env` file:
   ```bash
   cp .env.example .env
   ```

3. Edit `.env` with your OpenReview credentials.

## Running Tests

```bash
uv run pytest
```

## Submitting Changes

1. Fork the repository
2. Create a feature branch (`git checkout -b my-feature`)
3. Make your changes
4. Run the tests to make sure they pass
5. Commit with a clear message
6. Open a pull request

## Reporting Issues

Open an issue on GitHub with:
- What you expected to happen
- What actually happened
- Steps to reproduce
