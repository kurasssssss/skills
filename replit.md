# Anthropic Agent Skills Repository

## Overview
This is Anthropic's reference implementation of the Agent Skills standard for Claude. It contains skill definitions (markdown files) used to teach Claude specialized capabilities.

## Structure
- `skills/` — Collection of skill examples (algorithmic art, brand guidelines, canvas design, Claude API, etc.)
- `spec/` — The Agent Skills specification
- `template/` — A starter skill template

## Running the Project
A simple Python HTTP server (`serve.py`) serves the repository contents on port 5000.

```
python serve.py
```

## Tech Stack
- Python 3.12 (built-in HTTP server)
- Static file serving only — no database, no build step

## Deployment
Configured for autoscale deployment using `python serve.py`.
