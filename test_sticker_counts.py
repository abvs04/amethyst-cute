import os
import tempfile
import time
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch
os.environ['TELEGRAM_BOT_TOKEN']='123:test'
os.environ['AI_PROVIDER']='groq'
os.environ.pop('GROQ_API_KEY',None)
import bot
from sticker_counts import schema, track, count_sticker

class Counts(unittest.IsolatedAsyncioTestCase):
    async def test_dedup_exact_file_and_group_and_old_reply(self):
        with tempfile.TemporaryDirectory() as d, patch.object(bot,'DB', d+'/test.db'):
            chat_id=-1003989094166
            with bot.connection() as con:
                schema(con)
                con.execute('INSERT INTO sticker_tracking VALUES (?,?)',(chat_id,int(time.time())-5))
                for group, mid, sid in [(chat_id,1,'same'),(chat_id,1,'same'),(chat_id,2,'same'),(chat_id,3,'different'),(-2,1,'same')]:
                    track(con,group,NS(message_id=mid,sticker=NS(file_unique_id=sid)))
            old=NS(message_id=8153,sticker=NS(file_unique_id='same'),date=datetime.fromtimestamp(1,timezone.utc))
            message=NS(reply_to_message=old,reply_text=AsyncMock())
            update=NS(effective_chat=NS(id=chat_id,type='supergroup'),effective_message=message)
            await count_sticker(update,NS(args=[]),bot.connection)
            self.assertIn('2 recorded uses',message.reply_text.call_args.args[0])
            self.assertIn('not an all-time',message.reply_text.call_args.args[0])
            message.reply_to_message=None
            await count_sticker(update,NS(args=['https://t.me/c/3989094166/2']),bot.connection)
            self.assertIn('2 recorded uses',message.reply_text.call_args.args[0])
            await count_sticker(update,NS(args=['https://t.me/c/123/2']),bot.connection)
            self.assertIn('Reply directly',message.reply_text.call_args.args[0])

if __name__=='__main__': unittest.main()
