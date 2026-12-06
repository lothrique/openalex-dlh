"""Every ${VAR} used in docker-compose.yml must be documented in .env.example."""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# ${NAME} in compose interpolation; the uppercase-only pattern skips comment text like ${...}.
COMPOSE_VAR = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")
# NAME=value lines in .env.example
ENV_KEY = re.compile(r"^([A-Z][A-Z0-9_]*)=", re.MULTILINE)


def variables_used_in_compose() -> set[str]:
    text = (REPO_ROOT / "docker-compose.yml").read_text()
    return set(COMPOSE_VAR.findall(text))


def variables_documented_in_env_example() -> set[str]:
    text = (REPO_ROOT / ".env.example").read_text()
    return set(ENV_KEY.findall(text))


def test_compose_uses_some_variables() -> None:
    # Guards against the regex silently matching nothing.
    assert variables_used_in_compose()


def test_every_compose_variable_is_in_env_example() -> None:
    missing = variables_used_in_compose() - variables_documented_in_env_example()
    assert not missing, f"documented in neither .env.example: {sorted(missing)}"
