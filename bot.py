"""
Main bot entry point.

Commands:
  /emoji              start an Emoji Riddle round in this chat
  /hangman            start a Hangman round in this chat
  /hint               reveal a hint for the active round
  /skip               vote to skip the current round (see rules below)
  /veto                cancel a pending skip (must be a different person)
  /stop, /endgame      end whatever game is currently running in this chat
  /scores              show this chat's leaderboard
  /help                show how to play

Skip rules:
  - 1 person /skip            -> starts a 10 second countdown
  - a DIFFERENT person /veto  -> cancels the pending skip
  - a 2nd DIFFERENT person /skip -> skips immediately, no waiting
  (the same person can't skip twice to force it, and can't veto their own skip)

Gameplay happens by just typing normal messages in the group while a
round is active - the bot listens to every text message and checks it
against the active game for that chat.

Run:  python bot.py
Requires the BOT_TOKEN environment variable (see .env.example).
"""

import asyncio
import logging
import os
import re

# Newer Python versions (3.13+) no longer auto-create an event loop on the
# main thread, which python-telegram-bot 21.x's run_polling() relies on.
# Create one explicitly up front to avoid "There is no current event loop"
# errors on startup.
try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

import database as db
from games import emoji_riddles, hangman

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# In-memory cache of active games, keyed by chat_id.
# Rebuilt from SQLite on startup so a restart doesn't lose live rounds.
# Structure: {chat_id: {"type": "emoji" | "hangman", "state": {...}}}
ACTIVE_GAMES: dict[int, dict] = {}

# Track recently used words/riddles per chat to reduce immediate repeats.
RECENT_HISTORY: dict[int, list[str]] = {}
HISTORY_LIMIT = 8

# Track pending skip votes per chat.
# Structure: {chat_id: {"initiator_id": int, "job": Job}}
# Presence of a chat_id in this dict means a skip countdown is currently pending.
SKIP_VOTES: dict[int, dict] = {}
SKIP_COUNTDOWN_SECONDS = 10


def _display_name(user) -> str:
    return user.username or user.first_name or f"user{user.id}"


def _remember(chat_id: int, key: str):
    hist = RECENT_HISTORY.setdefault(chat_id, [])
    hist.append(key)
    if len(hist) > HISTORY_LIMIT:
        hist.pop(0)


def _answer_text(game: dict) -> str:
    """Human-readable answer for whatever game is active, used by /skip and reveals."""
    if game["type"] == "emoji":
        return game["state"]["answers"][0]
    elif game["type"] == "hangman":
        return game["state"]["word"]
    return "?"


def _end_round(chat_id: int):
    """Clear active game + any pending skip vote for this chat."""
    ACTIVE_GAMES.pop(chat_id, None)
    db.clear_game_state(chat_id)
    _cancel_pending_skip(chat_id)


def _cancel_pending_skip(chat_id: int):
    pending = SKIP_VOTES.pop(chat_id, None)
    if pending and pending.get("job"):
        pending["job"].schedule_removal()


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🎮 *Group Game Bot*\n\n"
        "/emoji - start an Emoji Riddle round\n"
        "/hangman - start a Hangman round\n"
        "/hint - reveal a hint for the active round\n"
        "/skip - vote to skip the current round\n"
        "/veto - cancel a pending skip (must be someone else)\n"
        "/stop or /endgame - end the current round\n"
        "/scores - show the leaderboard\n\n"
        "Once a round starts, just type your guess as a normal message - "
        "no slash needed. First correct guess wins the point(s)!\n\n"
        "*Skip rules:* 1 person's /skip starts a 10s countdown. A different "
        "person can /veto to cancel it, or a second different person can "
        "/skip again to skip immediately."
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


async def cmd_emoji(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    if chat_id in ACTIVE_GAMES:
        await update.message.reply_text(
            "A game is already running here! Use /stop to end it first."
        )
        return

    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("🟢 Easy", callback_data="emoji_difficulty:easy"),
        InlineKeyboardButton("🔴 Hard", callback_data="emoji_difficulty:hard"),
    ]])
    await update.message.reply_text(
        "🧩 *Emoji Riddles* - pick a difficulty:\n\n"
        "🟢 Easy: movie/show titles, short objects\n"
        "🔴 Hard: full sentences, idioms, longer phrases",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard,
    )


async def on_emoji_difficulty_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id

    if chat_id in ACTIVE_GAMES:
        await query.edit_message_text("A game is already running here! Use /stop to end it first.")
        return

    difficulty = query.data.split(":", 1)[1]
    await query.edit_message_text(f"Starting an emoji riddle ({difficulty})...")
    await _start_emoji_round(context, chat_id, difficulty)


async def _start_emoji_round(context: ContextTypes.DEFAULT_TYPE, chat_id: int, difficulty: str = "easy"):
    """Starts a fresh emoji riddle round in the given chat. Used by /emoji's
    difficulty picker and by auto-advance after a win/skip."""
    recent = RECENT_HISTORY.get(chat_id, [])
    riddle_state = emoji_riddles.new_riddle(difficulty=difficulty, exclude_recent=recent)
    _remember(chat_id, riddle_state["emoji"])

    ACTIVE_GAMES[chat_id] = {"type": "emoji", "state": riddle_state}
    db.save_game_state(chat_id, "emoji", riddle_state)
    _cancel_pending_skip(chat_id)

    diff_label = "🟢 Easy" if difficulty == "easy" else "🔴 Hard"
    await context.bot.send_message(
        chat_id,
        f"🧩 *Emoji Riddle!* ({diff_label})\nCategory: _{riddle_state['category']}_\n\n"
        f"{riddle_state['emoji']}\n\n"
        f"Type your guess in the chat. First correct answer wins! 🏆\n"
        f"(Stuck? Try /hint or /skip)",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_hangman(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    if chat_id in ACTIVE_GAMES:
        await update.message.reply_text(
            "A game is already running here! Use /stop to end it first."
        )
        return

    recent = RECENT_HISTORY.get(chat_id, [])
    word_state = hangman.new_word(exclude_recent=recent)
    _remember(chat_id, word_state["word"])

    ACTIVE_GAMES[chat_id] = {"type": "hangman", "state": word_state}
    db.save_game_state(chat_id, "hangman", word_state)
    _cancel_pending_skip(chat_id)

    await update.message.reply_text(
        f"🪢 *Hangman started!*\n\n{hangman.render_board(word_state)}\n\n"
        f"Type a single letter to guess, or the whole word if you're confident!\n"
        f"(Stuck? Try /hint or /skip)",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id in ACTIVE_GAMES:
        _end_round(chat_id)
        await update.message.reply_text("🛑 Game stopped.")
    else:
        await update.message.reply_text("No game is currently running here.")


async def cmd_hint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    game = ACTIVE_GAMES.get(chat_id)
    if not game:
        await update.message.reply_text("No game is currently running here.")
        return

    if game["type"] == "emoji":
        hint = emoji_riddles.get_hint(game["state"])
        await update.message.reply_text(f"💡 Hint: {hint}", parse_mode=ParseMode.MARKDOWN)
    elif game["type"] == "hangman":
        letter = hangman.get_hint(game["state"])
        db.save_game_state(chat_id, "hangman", game["state"])
        if letter is None:
            await update.message.reply_text("No more hints to give - every letter's already revealed!")
        else:
            await update.message.reply_text(
                f"💡 Hint: the letter *{letter.upper()}* is in the word (free, doesn't cost a life).\n\n"
                f"{hangman.render_board(game['state'])}",
                parse_mode=ParseMode.MARKDOWN,
            )


async def cmd_skip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    game = ACTIVE_GAMES.get(chat_id)
    if not game:
        await update.message.reply_text("No game is currently running here.")
        return

    user = update.effective_user
    name = _display_name(user)
    pending = SKIP_VOTES.get(chat_id)

    if pending is None:
        # First skip vote - start the countdown.
        # Store difficulty now so the timeout callback can auto-advance
        # even after _end_round clears ACTIVE_GAMES.
        difficulty = game["state"].get("difficulty") if game["type"] == "emoji" else None
        job = context.job_queue.run_once(
            _skip_timeout_callback,
            SKIP_COUNTDOWN_SECONDS,
            chat_id=chat_id,
            data={"chat_id": chat_id, "difficulty": difficulty},
            name=f"skip_{chat_id}",
        )
        SKIP_VOTES[chat_id] = {"initiator_id": user.id, "job": job, "difficulty": difficulty}
        await update.message.reply_text(
            f"⏭️ *{name}* wants to skip this round.\n"
            f"Skipping in {SKIP_COUNTDOWN_SECONDS}s unless someone else sends /veto, "
            f"or skips immediately if another person also sends /skip.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    if pending["initiator_id"] == user.id:
        await update.message.reply_text(
            f"{name}, you already started a skip vote - it needs someone *else* to confirm or veto it.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    # A different person skipping too - skip immediately.
    answer = _answer_text(game)
    difficulty = pending.get("difficulty")
    _end_round(chat_id)  # also calls _cancel_pending_skip which removes the job
    await update.message.reply_text(
        f"⏭️ *{name}* confirmed the skip! The answer was *{answer}*.",
        parse_mode=ParseMode.MARKDOWN,
    )
    if difficulty:
        await _start_emoji_round(context, chat_id, difficulty)
    else:
        await update.message.reply_text("Start another round with /hangman")


async def cmd_veto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    pending = SKIP_VOTES.get(chat_id)

    if pending is None:
        await update.message.reply_text("There's no pending skip to veto.")
        return

    user = update.effective_user
    name = _display_name(user)

    if pending["initiator_id"] == user.id:
        await update.message.reply_text(
            f"{name}, you can't veto your own skip request - someone else needs to."
        )
        return

    _cancel_pending_skip(chat_id)
    await update.message.reply_text(f"🚫 *{name}* vetoed the skip. Round continues!", parse_mode=ParseMode.MARKDOWN)


async def _skip_timeout_callback(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.data["chat_id"]
    difficulty = context.job.data.get("difficulty")
    game = ACTIVE_GAMES.get(chat_id)
    pending = SKIP_VOTES.get(chat_id)

    # Game was already cleared (manually stopped or won while countdown ran) — don't auto-advance
    if not game:
        SKIP_VOTES.pop(chat_id, None)
        return

    answer = _answer_text(game)
    _end_round(chat_id)
    await context.bot.send_message(
        chat_id,
        f"⏭️ Time's up! The answer was *{answer}*.",
        parse_mode=ParseMode.MARKDOWN,
    )
    if difficulty:
        await _start_emoji_round(context, chat_id, difficulty)
    else:
        await context.bot.send_message(chat_id, "Start another round with /hangman")


async def cmd_scores(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    board = db.get_leaderboard(chat_id)
    if not board:
        await update.message.reply_text("No scores yet - play a round first!")
        return

    lines = ["🏆 *Leaderboard*\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, (username, points) in enumerate(board):
        prefix = medals[i] if i < 3 else f"{i + 1}."
        lines.append(f"{prefix} {username} - {points} pts")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


# ---------------------------------------------------------------------------
# Free-text guess handling
# ---------------------------------------------------------------------------

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    game = ACTIVE_GAMES.get(chat_id)
    if not game or not update.message or not update.message.text:
        return

    text = update.message.text
    user = update.effective_user
    name = _display_name(user)

    if game["type"] == "emoji":
        await _handle_emoji_guess(update, context, chat_id, game, text, user, name)
    elif game["type"] == "hangman":
        await _handle_hangman_guess(update, context, chat_id, game, text, user, name)


async def _handle_emoji_guess(update, context, chat_id, game, text, user, name):
    state = game["state"]
    if emoji_riddles.check_guess(state, text):
        db.add_points(chat_id, user.id, name, 1)
        difficulty = state.get("difficulty", "easy")
        await update.message.reply_text(
            f"✅ *{name}* got it! The answer was *{state['answers'][0]}*.\n\n"
            f"⏭️ Next riddle coming up...",
            parse_mode=ParseMode.MARKDOWN,
        )
        _end_round(chat_id)
        await _start_emoji_round(context, chat_id, difficulty)


async def _handle_hangman_guess(update, context, chat_id, game, text, user, name):
    state = game["state"]
    cleaned = text.strip()

    # Whole-word guess
    if len(cleaned) > 1:
        if hangman.guess_word(state, cleaned):
            db.add_points(chat_id, user.id, name, 3)
            await update.message.reply_text(
                f"🎉 *{name}* solved it! The word was *{state['word'].upper()}*.\n\n"
                f"Start another round with /hangman",
                parse_mode=ParseMode.MARKDOWN,
            )
            _end_round(chat_id)
        # Wrong whole-word guesses are silently ignored (likely just chat noise)
        return

    # Single-letter guess - only accept clean a-z letters, ignore anything else
    if not re.fullmatch(r"[a-zA-Z]", cleaned):
        return

    result = hangman.guess_letter(state, cleaned, str(user.id))
    status = result["status"]

    if status == "already_guessed":
        return  # don't spam the chat for repeat guesses

    if status == "win":
        db.add_points(chat_id, user.id, name, 2)
        await update.message.reply_text(
            f"🎉 *{name}* guessed the last letter! The word was *{state['word'].upper()}*.\n\n"
            f"Start another round with /hangman",
            parse_mode=ParseMode.MARKDOWN,
        )
        _end_round(chat_id)
        return

    if status == "lose":
        await update.message.reply_text(
            f"{hangman.render_board(state)}\n\n"
            f"💀 Out of lives! The word was *{state['word'].upper()}*.\n\n"
            f"Start another round with /hangman",
            parse_mode=ParseMode.MARKDOWN,
        )
        _end_round(chat_id)
        return

    if status == "correct":
        db.add_points(chat_id, user.id, name, 1)

    # correct or wrong: update the board
    db.save_game_state(chat_id, "hangman", state)
    await update.message.reply_text(
        hangman.render_board(state), parse_mode=ParseMode.MARKDOWN
    )


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

def _restore_active_games():
    """Rebuild ACTIVE_GAMES from SQLite so a restart doesn't lose live rounds."""
    for chat_id, game_type, state in db.load_all_game_states():
        ACTIVE_GAMES[chat_id] = {"type": game_type, "state": state}
    if ACTIVE_GAMES:
        logger.info(f"Restored {len(ACTIVE_GAMES)} active game(s) from disk.")


def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "BOT_TOKEN environment variable is not set. "
            "Copy .env.example to .env, fill in your token, and load it "
            "(or export it directly) before running."
        )

    db.init_db()
    _restore_active_games()

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("start", cmd_help))
    app.add_handler(CommandHandler("emoji", cmd_emoji))
    app.add_handler(CommandHandler("hangman", cmd_hangman))
    app.add_handler(CommandHandler("hint", cmd_hint))
    app.add_handler(CommandHandler("skip", cmd_skip))
    app.add_handler(CommandHandler("veto", cmd_veto))
    app.add_handler(CommandHandler("stop", cmd_stop))
    app.add_handler(CommandHandler("endgame", cmd_stop))
    app.add_handler(CommandHandler("scores", cmd_scores))
    app.add_handler(CallbackQueryHandler(on_emoji_difficulty_chosen, pattern=r"^emoji_difficulty:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Registers the command list Telegram shows when a user types "/" in
    # the chat. Runs once on startup via post_init so it's set before polling begins.
    async def _post_init(application: Application):
        await application.bot.set_my_commands([
            ("emoji", "Start an Emoji Riddle round"),
            ("hangman", "Start a Hangman round"),
            ("hint", "Get a hint for the active round"),
            ("skip", "Vote to skip the current round"),
            ("veto", "Cancel a pending skip"),
            ("stop", "End the current round"),
            ("endgame", "End the current round"),
            ("scores", "Show the leaderboard"),
            ("help", "Show how to play"),
        ])

    app.post_init = _post_init

    logger.info("Bot starting (polling mode)...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
