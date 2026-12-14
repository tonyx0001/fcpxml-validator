import unittest
from copy import deepcopy
from compare import compare


class Transcode(unittest.TestCase):
    def setUp(self):
        self.src = {"streams": [
            dict(codec_type="video", width=1920, height=1080, duration="2",
                 start_time="0", color_range="tv", color_space="bt709",
                 color_transfer="bt709", color_primaries="bt709"),
            dict(codec_type="audio", duration="2", start_time="0")]}
        self.dst = deepcopy(self.src)
        self.video, self.audio = self.dst["streams"]

    def check(self):
        return compare(self.src, self.dst)

    def test_scale(self):
        self.video.update(width=960, height=540)
        self.assertEqual(self.check(), [])

    def test_range(self):
        self.video["color_range"] = "pc"
        self.assertEqual(self.check(), ["color_range: changed"])

    def test_missing(self):
        del self.video["color_space"]
        self.assertIn("missing", self.check()[0])

    def test_orientation(self):
        self.video["side_data_list"] = [{"rotation": -90}]
        self.assertIn("aspect", self.check()[0])
        self.video.update(width=1080, height=1920)
        self.assertEqual(self.check(), [])

    def test_anamorphic(self):
        self.video.update(width=1440, sample_aspect_ratio="4:3")
        self.assertEqual(self.check(), [])

    def test_boundary(self):
        self.audio.update(duration="1.950", start_time="0.05")
        self.assertEqual(self.check(), [])
        self.assertEqual(len(compare(self.src, self.dst, 49)), 2)

    def test_loss(self):
        self.dst["streams"].pop()
        self.assertEqual(self.check(), ["audio track missing"])

    def test_no_video(self):
        with self.assertRaises(ValueError):
            compare({"streams": []}, self.dst)


if __name__ == "__main__":
    unittest.main()
