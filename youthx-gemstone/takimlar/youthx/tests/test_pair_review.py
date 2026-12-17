import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np

from youthx.pair import PairDetector


class ReviewTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / 'pair.json').write_text('{"thresholds":[0.425,0.5]}')
        self.frame = SimpleNamespace(number=1, captured=1., surface='fabric',
                                     pixels=np.full((180,320,3),190,np.uint8))
        self.logits = np.full((14,14,4), -7.)
        self.logits[6:8,7,0] = 4.

    def detector(self, mode='guard'):
        if mode:
            (self.root / 'review.mode').write_text(mode)
        with patch.dict('sys.modules', onnxruntime=MagicMock()):
            detector = PairDetector(self.root, SimpleNamespace(roi=(58,8,160,164)), None)
        detector.net.run.return_value = [self.logits]
        return detector

    def test_rival_just_below_threshold_and_compatibility(self):
        self.logits[6:8,7,:2] = [.04,-.04]
        for mode in (None,'shadow'):
            self.assertEqual(self.detector(mode).predict(self.frame).flags,(True,False))
        self.assertIn('DURDUR',self.detector().predict(self.frame).error)

    def test_local_object_and_distant_object(self):
        detector = self.detector()
        self.logits[6:8,7,3] = -.1
        self.assertIn('nesne',detector.predict(self.frame).error)
        self.logits[:,:,3] = -7.
        self.logits[0:2,0,3] = -.1
        self.assertEqual(detector.predict(self.frame).flags,(True,False))
        self.logits[0:2,0,3] = 4
        self.assertIn('Nesneyi',detector.predict(self.frame).error)

    def test_independent_hits(self):
        self.logits[:2,0,1] = 3.
        self.assertEqual(self.detector().predict(self.frame).flags,(True,True))

    def test_dark_block_and_soft_shadow(self):
        detector = self.detector()
        self.frame.pixels[65:100,120:160] = 5
        self.assertIn('Koyu',detector.predict(self.frame).error)
        self.frame.pixels[54:114,115:175] = 120
        self.assertIn('Gölge',detector.predict(self.frame).error)

    def test_flip_and_expiry(self):
        detector = self.detector()
        self.assertEqual(detector.predict(self.frame).flags,(True,False))
        self.frame.captured += 1.5
        self.logits[6:8,7,:2] = [-6,4]
        self.assertIn('değişti',detector.predict(self.frame).error)
        self.frame.captured += 4
        self.logits[6:8,7,:2] = [4,-6]
        self.assertEqual(detector.predict(self.frame).flags,(True,False))

    def test_clean_near_miss_and_missing_calibration(self):
        detector = self.detector()
        self.logits.fill(-7)
        self.assertFalse(detector.predict(self.frame).error)
        self.logits[6:8,7,0] = -.4
        self.assertIn('Sınırda',detector.predict(self.frame).error)
        self.frame.surface = 'setup'
        self.assertIn('Kalibrasyon',detector.predict(self.frame).error)

    def test_offline_review_is_not_counted_as_a_correct_prediction(self):
        from PIL import Image
        from training.check_review import evaluate
        Image.fromarray(self.frame.pixels).save(self.root/'sample.png')
        manifest = self.root/'labels.csv'
        manifest.write_text('path,label\nsample.png,paint\n')
        self.logits[6:8,7,:2] = [.04,-.04]
        result = evaluate(manifest, self.detector().net, [.425,.5])['paint']
        self.assertEqual(result['base']['wrong'],1)
        self.assertEqual(result['guard']['review'],1)
        self.assertEqual(result['guard']['exact'],0)

    def test_spot_missing_from_model_is_reviewed_only_in_guard(self):
        self.logits.fill(-7)
        self.frame.pixels[48:51,78:81] = 15
        for mode in (None,'shadow'):
            result = self.detector(mode).predict(self.frame)
            self.assertFalse(result.error or result.spots)
        detector = self.detector()
        result = detector.predict(self.frame)
        self.assertIn('Siyah nokta', result.error)
        self.assertEqual([(b.left,b.top,b.right,b.bottom) for b in result.spots],
                         [(20,40,23,43)])
        self.frame.pixels.fill(190)
        self.assertFalse(detector.predict(self.frame).spots)

    def test_spots_preserve_existing_class_and_ignore_background(self):
        self.frame.pixels[40:46,80:86] = 10
        self.frame.pixels[120:124,152:156] = 20
        self.frame.pixels[30:36,5:11] = 10
        result = self.detector().predict(self.frame)
        self.assertEqual(result.flags, (True,False))
        self.assertEqual(len(result.spots),2)

    def test_weave_line_noise_ink_and_gradient(self):
        from youthx.black_spots import black_spots
        area = self.frame.pixels
        area[:] = np.linspace(95,220,320)[None,:,None]
        area[30,100] = 0
        area[60:62,80:170] = 10
        area[100:106,110:116] = [15,20,140]
        self.assertFalse(black_spots(area))
        area.fill(180)
        for i in range(10,160,15):
            area[50:54,i:i+4] = 80
        self.assertFalse(black_spots(area))
        area[100:104,120:124] = 5
        self.assertEqual(len(black_spots(area)),1)

    def test_spots_on_noisy_fabric(self):
        from youthx.black_spots import black_spots
        rng = np.random.default_rng(12)
        for size in (3,5,8,12):
            area = rng.integers(125,171,(164,160,3),dtype=np.uint8)
            self.assertFalse(black_spots(area))
            area[40:40+size,80:80+size] = 35
            self.assertEqual(len(black_spots(area)),1)
