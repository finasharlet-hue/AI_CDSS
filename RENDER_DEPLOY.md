# Render deploy (free demo)

Deploy this branch (`RENDER-DEPLOY`) as a Render Blueprint.
The Blueprint uses the free plan, so the app sleeps after 15 minutes without visitors.

## Steps

1. Push this branch to GitHub.
2. In Render: **New +** -> **Blueprint** -> pick the repository.
3. Render reads `render.yaml`. Click **Apply**.
4. Wait for the deploy. The link is `https://<service-name>.onrender.com`.
5. Open the link and click **Use demo account** (demo login is `doctor` / `doctor123`).

No API key is needed. The deploy branch uses the local StatPearls retriever
instead of OpenRouter. To use the LLM again, set `ENABLE_LLM_RAG=1` and add
an `OPEN_ROUTER` environment variable.

## Notes

- The first visit after sleep can take about one minute.
- The free disk is temporary. The bundled sample database is restored on each restart.
- `demo` mode is on by default in `render.yaml`. Set `DEMO_MODE=0` to hide it.
- The free plan has 512 MB RAM and 0.1 CPU.
