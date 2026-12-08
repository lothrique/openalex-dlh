#!/bin/sh
# Runs before every Bash command Claude Code wants to execute.
# The command arrives as JSON on stdin. Exit code 2 blocks it, 0 lets it run.
input=$(cat)
branch=$(git -C "$CLAUDE_PROJECT_DIR" branch --show-current)

# 1. No commits while main is checked out
if [ "$branch" = "main" ] && echo "$input" | grep -q 'git commit'; then
  echo "Blocked: you are on main. Create a branch first." >&2
  exit 2
fi

# 2. No pushes that name main ([^;&|"]* = stay inside the same command)
if echo "$input" | grep -qE 'git push[^;&|"]* main\b'; then
  echo "Blocked: never push to main. Open a pull request." >&2
  exit 2
fi
