# Publish To GitHub

## What Is Safe To Publish

Safe files in this export:

- `crypto_move_bot/`
- `crypto_move_bot.example.json`
- `README.md`
- `pyproject.toml`
- `docs/IMPLEMENTATION_NOTES.md`
- `docs/PRODUCT_PRD.md`
- `.gitignore`

## What Must Not Be Published

Do not publish any of the following:

- Real Feishu webhook URLs
- Local databases like `crypto_move_bot.sqlite3`
- Personal workspace memory files
- OpenClaw files
- Tokens, cookies, or logs

## Recommended Pre-Publish Checklist

1. Review `crypto_move_bot.example.json` and keep it generic.
2. Decide your open-source license before publishing.
3. Confirm there are no secrets in the repo.
4. Run the self-test once.
5. Make sure the README is the public-facing description you want.

## Suggested Publish Flow

```bash
cd ~/.openclaw/workspace/github-ready/crypto-move-bot
git init
git add .
git commit -m "Initial public release"
```

Then create a new empty GitHub repository and connect it:

```bash
git branch -M main
git remote add origin git@github.com:YOUR_GITHUB_USERNAME/crypto-move-bot.git
git push -u origin main
```

If you prefer HTTPS instead of SSH:

```bash
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/crypto-move-bot.git
git push -u origin main
```

## Final Manual Decisions

Before pushing publicly, you still need to decide:

- Public repo or private repo
- Which license to use
- Whether to keep product strategy docs public or private
