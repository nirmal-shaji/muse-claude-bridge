# Muse to Claude Code bridge

Use Claude Code on your laptops from the Meta Muse app on your phone. Ask Muse to run a command, fix
a bug or check on a project, and Claude Code does it on the laptop you name.

    Muse (Meta's cloud) -> tunnel -> bridge on the laptop -> that laptop's Claude Code

You can connect as many laptops as you like to one Muse account. Each laptop runs its own bridge and
is its own connector in Muse, with its own name, key, public domain and Claude login.

This is an unofficial project, not made or supported by Meta or Anthropic.

## Read this first

- **It gives remote control of your laptop.** Anyone with the key can run commands as you. Never
  share the key or paste it into a chat.
- **Replies go through Meta's cloud.** Claude is told to leave out secrets and customer data, but that
  is an instruction, not a guarantee.
- **Nobody approves prompts.** Claude runs in auto mode. The rules in your Claude Code settings still
  apply, and a step that needs approval does not run.
- **On a work laptop**, check that your employer allows this.

## What you need

- Linux with systemd, or macOS. Windows is not supported. macOS support has not been tried on a real
  Mac yet.
- Python 3.10 or newer, `git` and `curl`. On Ubuntu or Debian, also `sudo apt install python3-venv`.
- [Claude Code](https://code.claude.com/docs), installed and logged in.
- A tunnel, which gives the laptop a public HTTPS domain. Pick one below.

## Step 1: Pick a tunnel

| | ngrok | Your own tunnel |
|---|---|---|
| Who runs it | Setup does | You do |
| Several laptops | One free account per laptop, because each has only one address | One domain per laptop |
| Good for | Getting started quickly | Several laptops on one account |

**ngrok:** install [ngrok](https://ngrok.com/download) and sign up. Then have these two ready:
your address from <https://dashboard.ngrok.com/domains>, and your token from
<https://dashboard.ngrok.com/get-started/your-authtoken>.

**Your own tunnel**, such as Cloudflare Tunnel or Tailscale Funnel: point it at
`http://127.0.0.1:8765` and keep it running. Do not put a login page in front of it, because Muse
sends only the key.

## Step 2: Set up the laptop

    git clone https://github.com/nirmal-shaji/muse-claude-bridge.git
    cd muse-claude-bridge
    ./muse-bridge setup

Setup asks for:

| Question | Example |
|---|---|
| Name for this laptop | `office laptop` |
| Folder Claude starts in by default | `/home/me/projects` |
| Tunnel | `ngrok` or `own` |
| Public domain for this laptop | `my-name.ngrok-free.dev` |
| ngrok authtoken (ngrok only) | hidden as you paste |

It then starts the bridge and checks that it can be reached from the internet.

## Step 3: Connect Muse

1. Setup prints a message that starts with *"Create a custom connector called..."*. Send it in the
   Muse app.
2. Run `./muse-bridge key` on the laptop. Enter the key only in Muse's secure prompt.
3. If Muse offers it, set the connector to ask for approval on every action.
4. Check it by asking Muse: *"Ask Claude on office laptop for the laptop's hostname."*

## Step 4: Add your other laptops

Repeat steps 1 to 3 on each one, with a **different name and domain** every time. Three laptops means
three connectors in Muse.

## Using it

Name the laptop in your request:

- *"Ask Claude on office laptop which branch my project is on."*
- *"Ask Claude on home laptop to run the tests in /home/me/projects/shop and fix what fails."*
- *"List my recent Claude sessions on office laptop."*
- *"Continue the login bug session on office laptop."*
- *"Stop the task running on home laptop."*

Up to three tasks can run at once on each laptop. To pick up a Muse conversation on the laptop itself,
run `claude --resume <session_id>` in the project folder. A session that is open on the laptop is
copied, never written to.

## Commands

| Command | What it does |
|---|---|
| `./muse-bridge setup` | Set up, or change the name, folder, tunnel or domain. Keeps the key |
| `./muse-bridge status` | Check that it is running and reachable |
| `./muse-bridge stop` | Turn it off, now and at every login |
| `./muse-bridge start` | Turn it back on, now and at every login |
| `./muse-bridge key` | Show the key |
| `./muse-bridge new-key` | Replace the key. Do this at once if it may have leaked, then update Muse |
| `./muse-bridge logs` | Follow what Muse asks this laptop to do |
| `./muse-bridge test` | Run real Claude tasks through the public domain. Uses your Claude plan |

**Update:** `git pull && ./muse-bridge setup`. This stops any task that is running.

**Start at boot on Linux:** it normally starts when you log in. Run `loginctl enable-linger` to start
it at boot.

**Use another local port:** `MUSE_BRIDGE_PORT=9000 ./muse-bridge setup` the first time.

## If something goes wrong

| Problem | What to do |
|---|---|
| Muse can't reach the laptop | Check that it is on, awake and online, then run `./muse-bridge status` |
| `status` says "Not reachable" | Run the log command it prints. With your own tunnel, check that it is running |
| ngrok refuses the address | The address and token must come from the same ngrok account |
| Muse says "unauthorized" | Run `./muse-bridge key` and enter that key in Muse again |
| HTTP 421 | The domain in Muse must match the one given to `setup` |
| `claude` is not found | Install it, then run `setup` again. Do this too if you move this folder |
| Everything stops late in the month | ngrok's free plan has monthly limits. Check your usage there |

## What is stored on the laptop

- `~/.config/muse-claude-bridge/`: settings, the key and the ngrok token, readable only by you.
- `audit.log` in this folder: every request from Muse, including the full prompt.

Neither is in git.

## Remove it

1. Run `./muse-bridge stop`.
2. Delete the connector in Muse.
3. Delete `~/.config/muse-claude-bridge/`, this folder, and the service files: on Linux
   `~/.config/systemd/user/muse-claude-*.service`, on macOS
   `~/Library/LaunchAgents/muse-claude-*.plist`.

## Licence

[MIT](LICENSE)
