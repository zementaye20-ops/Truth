# Telegram Group Game Bot — Emoji Riddles + Hangman

A Telegram bot that runs two group-chat party games:

- **🧩 Emoji Riddles** — bot posts an emoji clue, first person to type the
  correct answer in the chat wins the round.
- **🪢 Hangman** — bot picks a secret word, the group guesses letters (or
  the whole word) by typing in the chat. Bot renders the gallows + blanks
  after every guess.

Scores persist per group chat in a local SQLite file, so leaderboards
survive bot restarts. Active rounds also survive restarts (the in-progress
word/riddle is saved to disk, not just memory).

## 1. Create your bot and get a token

1. Open Telegram, search for **@BotFather**, and start a chat.
2. Send `/newbot` and follow the prompts (choose a name and a username
   ending in `bot`).
3. BotFather will give you a token that looks like
   `123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`. Save it.
4. **Important:** by default, bots in groups can only see messages that
   start with `/`. Since guesses are typed as normal messages, you need to
   either:
   - Message **@BotFather** → `/setprivacy` → choose your bot → **Disable**,
     OR
   - Make the bot a group **admin** (admins always see all messages).
   Do this *before* adding the bot to your group, or re-add it after
   changing the setting.

## 2. Local setup

```bash
git clone <this project, or just copy the files>
cd telegram-game-bot
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and paste your real BOT_TOKEN
```

Load the `.env` file and run the bot:

```bash
export $(grep -v '^#' .env | xargs)   # loads BOT_TOKEN into your shell
python3 bot.py
```

You should see `Bot starting (polling mode)...` in the terminal. Add the
bot to a Telegram group, then try `/help`, `/emoji`, or `/hangman` in that
group.

## 3. Commands

| Command    | What it does                                  |
|------------|------------------------------------------------|
| `/help`    | Shows how to play                              |
| `/emoji`   | Starts an Emoji Riddle round                   |
| `/hangman` | Starts a Hangman round                         |
| `/hint`    | Reveals a hint for the active round            |
| `/skip`    | Votes to skip the current round (see below)    |
| `/veto`    | Cancels a pending skip (must be someone else)  |
| `/stop` or `/endgame` | Ends whatever round is currently active |
| `/scores`  | Shows the leaderboard for that group           |

Once a round is active, players just type normally in the chat — no
slash command needed for guesses.

When you type `/` in the chat, Telegram shows all of these as an
autocomplete menu (this is registered automatically on startup).

### Skip rules
- One person sends `/skip` → starts a 10 second countdown.
- A **different** person sends `/veto` → cancels the pending skip, round continues.
- A **different** second person sends `/skip` too → skips immediately, no waiting.
- The same person can't force a skip alone, and can't veto their own skip request.

## 4. Running this 24/7 (not on your own PC)

This script uses **polling** (`run_polling`), which just needs the
process to stay alive and have outbound internet access — no public URL
or open inbound port required. That makes it simple to host almost
anywhere. A few good options, roughly cheapest/simplest → more robust:

### Option A: A small always-on VPS (recommended, ~$4-6/mo)
Providers: DigitalOcean, Hetzner, Linode, Oracle Cloud (has a free tier).

```bash
# On the server (Ubuntu example):
sudo apt update && sudo apt install -y python3-venv git
git clone <your repo>   # or scp the files over
cd telegram-game-bot
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && nano .env   # paste your token, save

# Run it under systemd so it survives reboots and crashes:
sudo nano /etc/systemd/system/gamebot.service
```

Paste this into the systemd file (adjust paths/user):

```ini
[Unit]
Description=Telegram Game Bot
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
WorkingDirectory=/home/YOUR_USERNAME/telegram-game-bot
EnvironmentFile=/home/YOUR_USERNAME/telegram-game-bot/.env
ExecStart=/home/YOUR_USERNAME/telegram-game-bot/venv/bin/python3 bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Then:

```bash
sudo systemctl daemon-reload
sudo systemctl enable gamebot
sudo systemctl start gamebot
sudo systemctl status gamebot   # check it's running
journalctl -u gamebot -f        # live logs
```

This gives you true 24/7 uptime, auto-restart on crash, and auto-start on
server reboot. The SQLite file lives on the VPS's disk, so back it up
occasionally (`data/bot.db`) if you care about long-term score history.

### Option B: A platform-as-a-service (easiest, less hands-on)
Railway, Render, or Fly.io can all run a long-lived Python "worker"
process for a small monthly cost (some have limited free tiers). You'd
push this code to a git repo, connect it, set `BOT_TOKEN` as an
environment variable in their dashboard, and set the start command to
`python3 bot.py`. The catch: free tiers sometimes spin processes down
when idle, which would knock the bot offline — for true 24/7 you'll
likely want a paid "always on" tier. Also double check whether their
filesystem is persistent or ephemeral; if ephemeral, your SQLite file
(and thus scores) could reset on redeploy — in that case look at their
docs for a persistent volume/disk add-on.

### Option C: A spare Raspberry Pi / home server
Works fine and is free to run, but depends on your home internet/power
staying up — fine for casual use, less reliable than a VPS.

**Whichever you choose:** don't run this on your everyday PC for
real use, since closing your laptop or losing wifi kills the bot — that's
exactly why you flagged it. A $4-6/mo VPS with systemd (Option A) is the
most bulletproof and the most common way these are actually deployed.

## 5. Adding more games later

Each game lives in its own file under `games/` with simple functions
(`new_word`/`new_riddle`, a guess-checking function, a render function).
`bot.py` just imports these and wires them to commands + the message
handler. To add a third game (Word Chain, Mafia, etc.), follow the same
pattern: a `games/your_game.py` module, then a new `/command` and a
branch in `handle_message`.

## 6. Customizing the word/riddle banks

- Emoji riddles: edit the `RIDDLES` list in `games/emoji_riddles.py`.
  Each entry is `(emoji_string, [list of acceptable answers], category)`.
- Hangman words: edit the `WORDS` list in `games/hangman.py`.
  Each entry is `(word, category)`.

Both files are plain Python lists, so no special format to learn —
just add more tuples.
