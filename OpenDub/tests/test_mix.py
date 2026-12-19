import unittest
import numpy as np
import engine
import dialogue


class MixTests(unittest.TestCase):
    def test_multipliers(self):
        stems=np.array([[.05,.05],[.03,.03],[.2,-.2]],dtype=np.float32)
        for g in (0,.5,1,2):
            out=np.frombuffer(engine.mixed_pcm(stems,g),'<i2').reshape(-1,2)
            np.testing.assert_allclose(out/32767,(stems[:2]+g*stems[2]).T,atol=.00004)
        for g in (-1,2.01,float('nan')):
            with self.assertRaises(ValueError):
                engine.mixed_pcm(stems,g)

    def test_isolated_peak(self):
        stems=np.array([[285,0],[285,0],[0,.2]],dtype=np.float32)
        out=np.frombuffer(engine.mixed_pcm(stems,1),'<i2')/32767
        self.assertLessEqual(out.max(),.981)
        self.assertAlmostEqual(out[-1],.2,places=4)

    def test_context(self):
        self.assertNotIn('sus',dialogue.idioms([dict(en='I suspect nothing.')]))
        self.assertIn('yeah right',dialogue.idioms([dict(en='Yeah, right!')]))
        old=dict(en='Call me Sam.',zh='叫我山姆吧。',speaker='5')
        row=dict(en='Hello!',zh='',a=0,b=1,speaker='5')
        text,_=dialogue.prompt([old]+[dict(old,speaker='2',en='OK',zh='好')]*12,[row],[],'')
        self.assertIn('山姆',text)
