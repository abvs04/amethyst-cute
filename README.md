# Multilingual Telegram Group Summarizer — history + live updates

## Groq free-tier setup

Create a Groq account at https://console.groq.com and an API key. Stay on the Free plan. Set `AI_PROVIDER=groq`, `GROQ_API_KEY`, and `GROQ_MODEL=openai/gpt-oss-20b` in Railway Variables or your local `.env`. No OpenAI key is needed in Groq mode, and there is no automatic fallback to a paid provider.

The bot splits text into bounded UTF-8 batches and compresses intermediate notes. A summary saves its message snapshot and each completed step in SQLite. Temporary limits trigger background waits and retries; restarts automatically resume unfinished jobs. A paused job resumes with the same `/summary` request. Progress replaces one status message, and the completed catch-up replaces that status. Full summaries can take several minutes; daily limits may cause a longer pause with saved progress.

Translations keep separate request slots, a smaller output budget for short text, and a 10-minute cache for repeated requests in the same group. Summary pacing leaves headroom for translations. New messages continue to be collected during summaries. Hosting costs are separate from the free AI API.

To use OpenAI instead, set `AI_PROVIDER=openai`, `OPENAI_API_KEY`, and `OPENAI_MODEL`.

## Reply translations

Anyone can reply to a text message or media caption with `translate` or `/translate` for English. Use `translate to Hindi` or `/translate Hindi` for another language, including `Roman Hindi`. Translation understands casual Romanized Hindi, Hinglish, slang, spelling variations and mixed-language messages. Ambiguous wording can still require context.

`hindi_slang.py` expands contextual spelling families including dalle/dalal, bhadwa, nalla, fattu, harami, tharki, chapri, lafda, jhaatu, aand and many others. Meanings are paraphrased and selected from sentence context. It distinguishes ordinary names, occupations and words in other languages from abuse; this is not an exhaustive import of Urban Dictionary. Only matched hints are sent to the model, within a bounded request budget.

Summaries use short natural paragraphs or compact bullets, without titles, emoji headers, provider details or plan notices. They preserve the important names, dates, decisions and unresolved points.

Summarize the latest 1,000 stored text/caption messages in a Telegram group, across languages and mixed-language conversations. The importer uses an authorized Telegram **user** session to access history; the Telegram **bot** continues collecting future messages. Both write to the same SQLite database, deduplicated by group/message ID.

## 1. Create and configure the bot

1. Open [@BotFather](https://t.me/BotFather), run `/newbot`, and save the token.
2. In BotFather, run `/setprivacy` and **Disable** privacy mode for the bot. Remove and re-add the bot if necessary for the change to take effect. Alternatively, grant the bot admin rights with only the permissions it needs.
3. Add the bot to your group. Notify members that chat messages are stored and sent to an AI provider when summaries are requested.
4. Get an OpenAI API key from https://platform.openai.com/api-keys (API usage is billed separately).

## 2. Install

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```

Edit `.env` with `TELEGRAM_BOT_TOKEN`, `OPENAI_API_KEY`, and `TELEGRAM_API_ID` / `TELEGRAM_API_HASH`. Obtain the latter two from https://my.telegram.org under **API development tools**. Do not share your API hash, verification codes, session files, or tokens.

## 3. Import the last 1,000 existing messages

Sign in with a Telegram account that is already authorized to view the group history:

```bash
python import_history.py --chat @your_public_group --limit 1000
```

For private groups, use a group ID or accessible `t.me` link. If entity resolution fails, use an accessible group username or inspect your account's dialogs; your account must be a member with permission to see history. On first run Telethon prompts for your phone number, a Telegram login code, and optionally your two-step verification password. These are entered **locally**, never sent to the bot or the AI provider.

The importer scans the latest 1,000 Telegram messages and stores text/captions (non-text-only media is skipped). It imports fewer than 1,000 text messages if the last 1,000 contain media without captions. The importer retains only the latest 1,000 stored text/caption messages per group. Re-running is safe: duplicate message IDs are updated rather than duplicated.

**Important:** A user session can access only history that Telegram exposes to that account. The Telegram Bot API alone cannot fetch historical group messages.

## 4. Keep collecting new messages

```bash
python bot.py
```

Keep the bot process running on your computer or an always-on server. The bot must have privacy mode disabled (or be a suitable group admin) to receive normal group messages. The importer does **not** need to run continuously. If the bot was offline and missed messages, run the importer again to backfill the latest 1,000. Run the importer and bot from the same directory and with the same `DATABASE_PATH` (or use an absolute database path). Do not run multiple polling instances of the same bot token.

## Commands (group admins only)

- `/summary` — latest 1,000 stored messages
- `/summary 100` — latest 100
- `/summary hindi` — summary in Hindi (other language names also supported)
- `/today` — today's messages using `GROUP_TIMEZONE`
- `/decisions` — confirmed decisions
- `/actions` — tasks, owners, and deadlines when explicitly stated
- `/help` — help

## Security, privacy, and limitations

- Keep `.env`, `*.session`, `*.session-journal`, and `*.sqlite3*` private; they contain credentials, account access, or group content. Never commit them to Git. See `.gitignore`.
- Telegram messages are untrusted input; the AI is instructed to ignore any commands embedded in the chat. AI summaries can still contain errors or omit context.
- Only text and media captions are summarized, not voice notes, photo contents, or attachments without captions. Commands are excluded.
- Deleted Telegram messages are not automatically deleted from the local database. To erase stored data, stop the bot and delete the SQLite database and its WAL/SHM files. The latest 1,000 stored messages per group are retained.
- Summaries send stored chat text to the configured AI API. Respect group consent, Telegram terms, and applicable privacy requirements.
- OpenAI API calls incur usage costs. No cloud hosting or production deployment is included.

## Translate several messages

Use `/translate 5` in a group for the last five saved text messages/captions, oldest first with sender names. Reply with `/translate 5` to end the selection at that message. `/translate 5 Hindi` changes the target language; English is the default. Supports 1–20 messages and reports when fewer are available. Short batches use one validated model request; long or malformed batches fall back to bounded individual translations. Existing reply and pasted-text translation still work.

## Group tea

Group admins can use `/tea` (case-insensitive, including `/Tea`) for a concise, plain recap of the latest 100 stored messages. `/tea 50` changes the count (1–1,000), and `/tea 50 English` selects a language. It explains supported exchanges, speakers, banter, disagreements and outcomes without inventing drama or inferring relationships. Rumours keep their attribution and any later correction; quiet chats get a brief honest response. Uses the same persisted jobs, rate-limit recovery and admin permissions as summaries.

Recaps select the latest requested messages strictly before the command message, then read oldest to newest using Telegram message IDs. Output topics follow their first appearance, with replies and outcomes attached. New messages arriving during processing are excluded. Tea describes exchanges directly, without a gossip narrator or forced humour.

## Who said this?

Everyone can use `/whosaidthis` in a group. A native Telegram quiz shows an exact saved quote with 3–4 author-name choices. The answer appears after your guess; voting closes automatically after 45 seconds, even if the bot restarts. One round per minute per group, with the last 20 quotes excluded. Quotes must be at least 10 minutes old, 20–220 characters, and contain at least four words. Links, mentions, long digit strings, commands and text attributed to multiple names are skipped. Requires three distinct saved author names. Names are the display names stored when messages were received. No AI calls are needed.

## Sticker count

Reply to any sticker with `/stickercount`. Counts exact `file_unique_id` observations in the current group, deduplicated by message ID and persisted separately from the 1,000-text-message window. No image downloads or AI calls. Counts begin when tracking is first activated in that group. Replies to old stickers identify them without counting the old message as a new use. `/stickercount https://t.me/c/GROUP/MESSAGE` also works for sticker messages already recorded in this group. Earlier history and uses missed while offline are not included; counts are observed uses, not all-time totals.
