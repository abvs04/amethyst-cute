"""Deduplicated, per-group sticker observations; never claim unobserved history."""
import re
import time
from datetime import datetime, timezone


def schema(con):
    con.execute('CREATE TABLE IF NOT EXISTS sticker_tracking (chat_id INTEGER PRIMARY KEY, started INTEGER NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS sticker_messages (chat_id INTEGER NOT NULL, message_id INTEGER NOT NULL, sticker_id TEXT NOT NULL, PRIMARY KEY(chat_id,message_id))')
    con.execute('CREATE INDEX IF NOT EXISTS sticker_lookup ON sticker_messages(chat_id,sticker_id)')


def track(con, chat_id, message):
    sticker = getattr(message, 'sticker', None)
    if sticker:
        con.execute('INSERT OR IGNORE INTO sticker_tracking VALUES (?,?)', (chat_id, int(time.time())))
        con.execute('INSERT OR IGNORE INTO sticker_messages VALUES (?,?,?)', (chat_id, message.message_id, sticker.file_unique_id))


async def record_sticker(update, context, connection):
    chat, message = update.effective_chat, update.effective_message
    if not chat or chat.type not in ('group', 'supergroup') or not message:
        return
    with connection() as con:
        schema(con)
        track(con, chat.id, message)


async def count_sticker(update, context, connection):
    chat, message = update.effective_chat, update.effective_message
    if not chat or chat.type not in ('group', 'supergroup'):
        await message.reply_text('Reply to a sticker with /stickercount inside the group.')
        return
    original = getattr(message, 'reply_to_message', None)
    sticker = getattr(original, 'sticker', None)
    args = context.args or []
    with connection() as con:
        schema(con)
        con.execute('INSERT OR IGNORE INTO sticker_tracking VALUES (?,?)', (chat.id, int(time.time())))
        sticker_id = sticker.file_unique_id if sticker else None
        if original and sticker:
            # A reply identifies the file; it does not backdate the tracking window.
            start = con.execute('SELECT started FROM sticker_tracking WHERE chat_id=?', (chat.id,)).fetchone()[0]
            if original.date.timestamp() >= start:
                track(con, chat.id, original)
        if not sticker_id and args:
            link = re.fullmatch(r'https://t\.me/c/(\d+)/(\d+)(?:\?[^\s]*)?', args[0])
            if link and int('-100' + link[1]) == chat.id:
                row = con.execute('SELECT sticker_id FROM sticker_messages WHERE chat_id=? AND message_id=?', (chat.id, int(link[2]))).fetchone()
                sticker_id = row[0] if row else None
        if sticker_id:
            count = con.execute('SELECT COUNT(*) FROM sticker_messages WHERE chat_id=? AND sticker_id=?', (chat.id, sticker_id)).fetchone()[0]
            started = con.execute('SELECT started FROM sticker_tracking WHERE chat_id=?', (chat.id,)).fetchone()[0]
    if not sticker_id:
        await message.reply_text('Reply directly to that sticker with /stickercount. I can use a message link only after I’ve recorded that sticker message.')
        return
    date = datetime.fromtimestamp(started, timezone.utc).strftime('%d %b %Y, %H:%M UTC')
    await message.reply_text(f'This sticker: {count} recorded use' + ('s' if count != 1 else '') + f' in this group since {date}.\nEarlier uses aren’t included; this is not an all-time total.')
