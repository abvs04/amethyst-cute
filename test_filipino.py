import os
import unittest
import re
from types import SimpleNamespace as NS

os.environ['TELEGRAM_BOT_TOKEN'] = '123456:test'
os.environ['AI_PROVIDER'] = 'groq'
os.environ.pop('GROQ_API_KEY', None)
import bot


class FilipinoTranslation(unittest.TestCase):
    def test_raket_hint_covers_report_and_inflections_not_english(self):
        hint = 'Tagalog raket: usually a side gig/hustle'
        for source in ['Hindi masyado kase pwet mo may raket', 'May RAKET ako',
                       'rumaraket', 'raketera', 'raket-raket', 'rakets']:
            self.assertIn(hint, bot.translation_instructions(source))
        for source in ['The rocket launched', 'rocket science', 'bracket']:
            self.assertNotIn(hint, bot.translation_instructions(source))
        # Sports uses retain an explicit alternative, not a forced hustle substitution.
        self.assertIn('in sports, a racket', bot.translation_instructions('raket sa badminton'))
        for pattern, _ in bot.FILIPINO_SLANG_HINTS:
            re.compile(pattern)

    def test_reply_defaults_to_english(self):
        msg = NS(text='/translate', reply_to_message=NS(text='di nmn ako galit, charot', message_id=12))
        self.assertEqual(bot.translation_request(msg, -1)[:2], ('di nmn ako galit, charot', 'English'))

    def test_contextual_hints_and_boundaries(self):
        for source, expected in [('tangina mo', 'strong profanity'), ('sana all', 'teasing envy'),
                                 ('chz', 'not a sincere claim'), ('di nmn sya', 'gender-neutral')]:
            self.assertIn(expected, bot.translation_instructions(source))
        self.assertNotIn('Relevant slang meanings', bot.translation_instructions('The charismatic guitarist arrived.'))
        self.assertIn('never assume Hindi', bot.translation_instructions('chz'))

    def test_language_names_are_not_inline_source(self):
        for target in ['Tagalog', 'Filipino', 'Taglish']:
            self.assertIsNone(bot.translation_request(NS(text='/translate ' + target), -1)[0])


if __name__ == '__main__':
    unittest.main()
