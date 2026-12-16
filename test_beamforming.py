import unittest
from unittest.mock import patch

import numpy as np

from scripts.Beamforming import Beamformer


class BeamformerSNRTests(unittest.TestCase):
    def test_process_estimates_snr_from_recorded_silence(self):
        fs = 1000
        delay = 40
        rng = np.random.default_rng(42)
        source = rng.normal(0, 0.1, 2 * fs)

        def record(playback, samplerate, channels):
            self.assertEqual((samplerate, channels), (fs, 1))
            delayed = np.concatenate((np.zeros(delay), playback[:-delay]))
            reflected = np.concatenate((np.zeros(3), delayed[:-3]))
            recording = 0.3 * delayed + 0.2 * reflected
            recording += rng.normal(0, 0.005, len(playback))
            return recording[:, None]

        bf = Beamformer(fs=fs)
        with patch("scripts.Beamforming.sd.playrec", side_effect=record), \
             patch("scripts.Beamforming.sd.wait"):
            result = bf.process(source)

        self.assertEqual(bf.lag, delay)
        noise_power = np.var(bf.output[100:400])
        signal_power = np.var(bf.output[750 + delay:2250 + delay])
        expected = 10 * np.log10((signal_power - noise_power) / noise_power)
        self.assertAlmostEqual(result, expected)
        self.assertEqual(result, bf.snr)
        self.assertGreater(result, 15)

    def test_zero_noise_power_is_reported(self):
        bf = Beamformer(fs=1000)
        bf.input = np.concatenate((np.zeros(500), np.ones(1000), np.zeros(1000)))
        bf.output = bf.input.copy()
        with self.assertRaisesRegex(ValueError, "puissance du bruit"):
            bf.calculate_SNR(750, 1250)
        self.assertIsNone(bf.snr)

    def test_signal_no_stronger_than_noise_is_reported(self):
        bf = Beamformer(fs=1000)
        bf.input = np.concatenate((np.zeros(500), np.ones(1000), np.zeros(1000)))
        bf.output = np.tile([1.0, -1.0], 1250)
        correlation = np.zeros(2 * len(bf.input) - 1)
        correlation[len(bf.input) - 1] = 1
        with patch("scripts.Beamforming.correlate", return_value=correlation):
            with self.assertRaisesRegex(ValueError, "ne dépasse pas"):
                bf.calculate_SNR(750, 1250)
        self.assertIsNone(bf.snr)


if __name__ == "__main__":
    unittest.main()
