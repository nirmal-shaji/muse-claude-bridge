# Muse to Claude Code bridge

Use Claude Code on your laptops from the Meta Muse app. Each laptop runs its own bridge and shows up
in Muse as its own connector, for example "Claude on home laptop" and "Claude on office laptop".

    Muse (Meta's cloud) -> tunnel -> bridge on the laptop -> that laptop's Claude Code

Every laptop has its own name, key, public domain and Claude login. Nothing is shared between them.

## Before you start

- **It gives remote control of the laptop.** Anyone with the key can run commands as you.
- **Replies go through Meta's cloud.** Claude is told to leave out secrets and customer data, but that
  is an instruction, not a guarantee. On a work laptop, check that your employer allows this.
- Claude runs in auto mode, and nobody can approve prompts from the phone. The rules in your Claude
  Code settings still apply.

## Set up a laptop

You need Linux (with systemd) or macOS, Python 3.10+, [Claude Code](https://code.claude.com/docs)
logged in, and a public HTTPS domain that reaches the laptop.

1. Get the domain for this laptop, either way:
   - **ngrok** (setup runs it for you): install [ngrok](https://ngrok.com/download) and copy your
     address from <https://dashboard.ngrok.com/domains>. A free ngrok account has only one, so two
     laptops cannot share a free account.
   - **Your own tunnel**, such as Cloudflare Tunnel or Tailscale Funnel: point it at
     `http://127.0.0.1:8765` and keep it running yourself. Setup only needs its domain. Do not put a
     login page in front of it, because Muse sends only the key.
2. Run:

       git clone https://github.com/nirmal-shaji/muse-claude-bridge.git
       cd muse-claude-bridge
       ./muse-bridge setup

3. Follow the steps it prints to add the connector in Muse.

Repeat on every laptop, with a different name each time. Then ask Muse, for example:
*"Ask Claude on office laptop which branch my project is on."*

## Commands

| Command | What it does |
|---|---|
| `./muse-bridge setup` | Set up, or change the name, folder, tunnel or domain. Keeps the key |
| `./muse-bridge status` | Check that it is running and reachable |
| `./muse-bridge stop` / `start` | Turn it off or on, including at login |
| `./muse-bridge key` / `new-key` | Show the key, or replace it |
| `./muse-bridge logs` | Follow what Muse asks this laptop to do |
| `./muse-bridge test` | Run real Claude tasks through the public address |

To use another local port: `MUSE_BRIDGE_PORT=9000 ./muse-bridge setup` the first time.

To update: `git pull && ./muse-bridge setup`. Restarting the bridge stops any task it is running.

## Good to know

- The laptop must be on, awake and online. On Linux it starts when you log in; to start it at boot,
  run `loginctl enable-linger`.
- If you move the folder or reinstall Claude Code somewhere else, run `setup` again.
- A session that is open on the laptop is copied, never written to. Resume any run on the laptop with
  `claude --resume <session_id>`.
- Settings, the key and the ngrok token are in `~/.config/muse-claude-bridge/`, readable only by you.
  Requests, including the full prompts, are logged in `audit.log`. Neither is in git.
