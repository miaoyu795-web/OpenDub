import os
from pathlib import Path
import shutil
import tempfile
import unittest
import wave
import numpy as np
import engine as e


class TestEngine(unittest.TestCase):
    def test_bilingual(self):
        s='1\r\n00:00:02,040 --> 00:00:03,090\r\nGood morning!\r\n早上好！'
        rows=e.read_srt(s)
        self.assertEqual(rows,[dict(a=2.04,b=3.09,en='Good morning!',zh='早上好！')])
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/'out.srt'
            e.write_srt(file,rows)
            self.assertEqual(rows,e.read_srt(file.read_text(encoding='utf-8-sig')))

    def test_bad_subtitle(self):
        with self.assertRaises(ValueError):
            e.read_srt('no timings')

    def test_cut_after_speech(self):
        x=np.zeros((e.RATE*14,2),dtype='float32')
        self.assertEqual(e.cut_point(x,[dict(a=7,b=11)],0),11*e.RATE)
        self.assertLess(e.cut_point(x,None,0),len(x))

    def test_no_consent(self):
        with self.assertRaises(PermissionError):
            e.run('does-not-exist',None,None,None)

    def test_audio_fit(self):
        x=.12*np.sin(2*np.pi*190*np.arange(80000)/e.RATE)
        y=e.match_delivery(x,x,e.RATE)
        self.assertGreater(len(y),e.RATE*.94)
        self.assertLessEqual(len(y),e.RATE)
        self.assertLess(np.max(abs(y)),1)

    def test_silence(self):
        with self.assertRaises(RuntimeError):
            e.match_delivery(np.zeros(12000),np.zeros(2000),4000)

    @unittest.skipUnless(os.getenv('RUN_MODELS'),'Set RUN_MODELS=1 after installing weights')
    def test_real_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            shutil.copy(e.ROOT/'examples/Rain.mp4',root/'input.mp4')
            chunks=[]
            rows=e.run(root,e.Dubbing(),print,lambda i,a,b,*_:chunks.append((a,b)),True)
            self.assertGreaterEqual(len(rows),3)
            self.assertTrue(all(row['zh'] for row in rows))
            self.assertGreaterEqual(len(chunks),2)
            self.assertEqual(chunks[0][0],0)
            self.assertEqual(chunks[0][1],chunks[1][0])
            self.assertTrue((root/'OpenDub.mp4').stat().st_size>10000)
            with wave.open(str(root/'mix.wav')) as w:
                self.assertAlmostEqual(w.getnframes()/w.getframerate(),18,delta=.1)
                self.assertEqual(w.getnchannels(),2)
