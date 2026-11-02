#!/bin/sh
# Push the committed code to a Hugging Face Docker Space.
# usage: HF_TOKEN=hf_xxx sh deploy/push-space.sh <user>/<space>
# The Space needs these secrets (Settings > Variables and secrets):
#   GROQ_API_KEY, DEMO_PASSWORD, SESSION_SECRET
set -e
SPACE="$1"
[ -n "$SPACE" ] || { echo "usage: HF_TOKEN=... sh deploy/push-space.sh <user>/<space>"; exit 1; }
[ -n "$HF_TOKEN" ] || { echo "HF_TOKEN is not set"; exit 1; }

ROOT=$(git rev-parse --show-toplevel)
WORK=$(mktemp -d)
git -C "$ROOT" archive HEAD | tar -x -C "$WORK"
cp "$ROOT/deploy/space-README.md" "$WORK/README.md"

cd "$WORK"
git init -q -b main
git add -A
git -c user.name="deploy" -c user.email="deploy@localhost" commit -q -m "Deploy $(git -C "$ROOT" rev-parse --short HEAD)"
git push -q --force "https://user:${HF_TOKEN}@huggingface.co/spaces/${SPACE}" main
echo "pushed to https://huggingface.co/spaces/${SPACE}"
rm -rf "$WORK"
