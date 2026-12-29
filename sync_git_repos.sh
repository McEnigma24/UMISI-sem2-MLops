#!/bin/bash

clear

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || {
  echo "Nie jesteś w repozytorium git." >&2
  exit 1
}

if [[ -n "$(git -C "$ROOT" status --porcelain)" ]]; then
  if large=$(find "$ROOT" -type f -size +50M ! -path '*/.git/*' -print 2>/dev/null) && [[ -n "$large" ]]; then
    echo "Pliki >50MB — przerwano:" >&2
    echo "$large" >&2
    exit 1
  fi
  git -C "$ROOT" add -A
  git -C "$ROOT" commit --no-verify -m "quick"
  git -C "$ROOT" push
else
  echo "Brak zmian — nic do commita."
fi

git -C "$ROOT" pull --rebase
clear
