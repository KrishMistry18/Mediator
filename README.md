# Mediator

Mediator is a multi-agent code review system powered by Python, FastAPI, and an intelligent debate loop. Rather than relying on a single language model prompt to catch bugs, Mediator pits specialized AI agents against one another to surface, debate, and resolve code issues.

## Architecture

Mediator orchestrates a panel of specialized agents:

1. **Adversary Panel**: Composed of three distinct lenses that act simultaneously:
   - **SecurityLens**: Finds exploitable vulnerabilities, SQL injections, authentication flaws, and crypto misuse. Outputs CWE IDs and severity.
   - **SpecLens**: Strictly checks whether the implementation matches the original task requirements.
   - **LogicLens**: Hunts for logical flaws, off-by-one errors, null handling, race conditions, and algorithm complexity issues.
2. **Author**: Responds to the critiques raised by the Adversary Panel, fixing the code and justifying design decisions.
3. **Mediator**: Oversees the debate between the Author and Adversaries. Evaluates the fixes, checks for convergence, and decides when the debate is resolved. Produces a structured JSON verdict covering remaining vulnerabilities, requirements met, and issues resolved.

### Convergence-Aware Debate Loop

The system operates in a debate loop until the Mediator signals convergence. The loop exits early when the Mediator determines that `open_issues == 0` or agreement reaches ≥ 0.9.

## Features

- **Pluggable Personas**: Easily swap in new adversarial personas (e.g., "OWASP attacker" or "Strict PEP8 reviewer") directly inside `config.toml` without touching any Python code.
- **Git Diff Mode**: Run reviews specifically on changed code hunks using `python -m mediator review --diff HEAD~1`. The agents will focus only on what actually changed rather than the entire file.
- **Structured JSON Output**: The Mediator produces deterministic JSON findings including severity, debate_round_triggered, finding_type, and resolution status.
- **Web IDE + Debate Replay**: Run the local web interface to interactively request reviews, execute terminal verification, and seamlessly replay the debate turn-by-turn using the `/replay/<log_id>` route.

## Setup & Configuration

Mediator requires **Python 3.10+**.

```bash
# Clone the repo and enter the directory
git clone https://github.com/KrishMistry18/Mediator.git
cd Mediator

# Install dependencies
pip install -r requirements.txt
```

### LLM API Setup
Mediator is designed to run completely locally, pointing to an OpenAI-compatible endpoint such as [LM Studio](https://lmstudio.ai/) running at `http://localhost:1234/v1`. 

### `config.toml`

Configure your models and personas inside `config.toml`. You can configure a specific persona for the adversary like so:

```toml
[agents.adversary]
provider = "local"
model = "deepseek-coder-v2"
temperature = 0.7
persona = "OWASP attacker"
```

Use `secrets.toml` to define API keys for any cloud providers (if applicable).

## Usage

### CLI Code Review

Review a specific file against a task description:
```bash
python -m mediator review "Implement JWT login" path/to/auth.py
```

Review only Git changes (diff mode):
```bash
python -m mediator review --diff HEAD~1 "Added input validation"
```

### Web IDE & Replay

Start the web UI:
```bash
python -m mediator web
```
Navigate to `http://localhost:8000`. You can browse files, request reviews, and run verification steps interactively. 

To replay a previous review debate, simply visit:
`http://localhost:8000/replay/<log_id>`
(e.g., `http://localhost:8000/replay/20260618_143000_auth.json`).

## Logs

All debates are persisted into the `logs/` directory as both `.md` files for readability and `.json` files to power the Web Replay interface.
