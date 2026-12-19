from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

import engine
import dialogue as d


def cue(en, speaker='1', zh=''):
    return dict(en=en,zh=zh,speaker=speaker,a=0,b=2)


class DialogueTests(unittest.TestCase):
    def test_reference_across_blocks(self):
        v=d.Voices('auto')
        def row(en,seconds):
            return dict(en=en,pcm=np.tile([.05,-.05],22050*seconds))
        first=[row('first',2),row('second',3),row('better',4)]
        later=[row('later',5)]
        a,b=np.eye(2)
        with patch.object(v,'embed',side_effect=[a,b,a,a]):
            v.assign(first)
            v.assign(later)
        self.assertEqual([r['speaker'] for r in first+later],['1','2','1','1'])
        self.assertEqual(v.references['1'][1],'better')
        self.assertEqual(v.references['2'][1],'second')
        self.assertFalse(d.Voices('auto').references)

    def test_lock_and_manual_srt(self):
        row=engine.read_srt('1\n00:00:00,100 --> 00:00:01,210\n[A] You bet!\n当然！')[0]
        self.assertEqual(row['en'],'You bet!')
        self.assertEqual(d.Voices('single').identify(None,'B'),'1')
        self.assertEqual(d.Voices('auto').identify(None,'A'),'A')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'x.srt'
            engine.write_srt(path,[row])
            self.assertEqual([row],engine.read_srt(path.read_text('utf-8-sig')))

    def test_context_alignment(self):
        prior=[cue('What happened?')]
        group=[cue('Flat tire.',zh='爆胎了。'),cue('Great.'),cue('Seriously?')]
        future=[cue('Now we will miss the flight.')]
        with patch.object(d,'complete',return_value={'1':'错误','2':'真够倒霉的。'}) as model:
            d.translate(None,prior,group,future,'机场',print,lambda _: '真的？')
        text=model.call_args.args[1]
        for x in ('What happened?','miss the flight','机场','爆胎了。'):
            self.assertIn(x,text)
        self.assertEqual([r['zh'] for r in group],['爆胎了。','真够倒霉的。','真的？'])
        self.assertTrue(group[2]['fallback'])
        self.assertEqual(len(prior),4)

    def test_duplicate_retry(self):
        group=[cue('Do you remember?'),cue('Of course.', '2')]
        results=[{'1':'当然。','2':'当然。'},{'1':'你还记得吗？'},{'1':'当然。'}]
        with patch.object(d,'complete',side_effect=results):
            d.translate(None,[],group,[],'',print,None)
        self.assertEqual([r['zh'] for r in group],['你还记得吗？','当然。'])

    def test_irony(self):
        self.assertEqual(d.ironic_reply('Great!', '真心高兴','太棒了！'),'太棒了！')
        self.assertEqual(d.ironic_reply('Great!', '讽刺','太棒了！'),'这下可好。')

    def test_short_reply(self):
        for question,expected in [('Want some more coffee?', '不用了，谢谢。'),('How are you feeling now?', '我挺好的。')]:
            group=[cue("I'm good.",'2')]
            d.translate(None,[cue(question)],group,[],'',print,None)
            self.assertEqual(group[0]['zh'],expected)

    @unittest.skipUnless(os.getenv('RUN_MODELS') and engine.context_ready(),'Local Qwen required')
    def test_local_context(self):
        group=[cue('Great. Just what I needed.','2')]
        d.translate(engine.MODELS,[cue('The airline lost our bags again.')],group,[],'',print,lambda _: self.fail('fallback'))
        print(group[0]['zh'])
        self.assertTrue(group[0]['zh'])
