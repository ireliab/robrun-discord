# ROB RUN new-server watch → Discord

Posts a message to a Discord channel whenever a new ROB RUN server opens
(US by default). Runs on GitHub Actions every ~5 minutes, so your computer
can be off.

Server data: [robruntracker.com](https://robruntracker.com) (free to reuse
with visible attribution; every message links back to it).

## Setup

1. **Discord webhook** – in your Discord server: channel ⚙️ *Edit Channel* →
   *Integrations* → *Webhooks* → *New Webhook* → *Copy Webhook URL*.
   Treat this URL like a password.
2. **GitHub repo** – push this folder to a **public** repository
   (public repos get unlimited Actions minutes; a private repo would use
   ~8,600 minutes a month at this schedule, over the 2,000 free).
   The webhook URL is stored as a secret, never in the code.
3. **Secret** – repo *Settings* → *Secrets and variables* → *Actions* →
   *New repository secret*, name `DISCORD_WEBHOOK_URL`, paste the URL.
   (Or run `gh secret set DISCORD_WEBHOOK_URL` and paste it when asked.)
4. **Start** – *Actions* tab → *ROB RUN new-server watch* → *Run workflow*.
   The first run only records the current servers; alerts start on later runs.

## Settings

In `.github/workflows/watch.yml`:

- `ROBRUN_REGION`: `us-0`, `eu-0` or `all`
- `ROBRUN_TYPE`: `first-timers`, `veterans` or `all`

## Good to know

- GitHub often starts scheduled runs a few minutes late, so expect alerts
  roughly 5–15 minutes after a server opens.
- GitHub pauses scheduled workflows in public repos after 60 days without
  any commit; re-enable it from the Actions tab (or push any change).
- To stop: Actions tab → the workflow → ⋯ → *Disable workflow*.
