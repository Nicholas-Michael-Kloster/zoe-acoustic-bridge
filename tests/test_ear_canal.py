#!/usr/bin/env python3
"""Automated verification tests for Zoe Acoustic & Cross-Modal Transducer."""

from __future__ import annotations

import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import ear_canal as ec  # noqa: E402
import zoe_wake_word as zww  # noqa: E402


class TestEarCanalBridge(unittest.TestCase):
    def test_wake_and_sleep_phrase_detection(self) -> None:
        for ok_phrase in (
            "Hi Zoe, it's Nick",
            "hi zoe its nick",
            "Hello Zoe",
            "Hi Zoe",
            "Hey Zoey, it's Nick!",
            "Hello Zoe this is Nicholas",
            "Hi Zoe, it's Nick, can we listen to whales?",
        ):
            self.assertTrue(zww.is_wake_phrase(ok_phrase), f"Missed wake phrase: {ok_phrase}")
        for non_wake in ("Hi there friend", "The weather is nice today", "Zoe built a CAD model"):
            self.assertFalse(zww.is_wake_phrase(non_wake), f"False wake trigger: {non_wake}")
        for sleep_p in ("Bye Zoe", "goodbye zoey", "Zoe, go to sleep", "standby zoe"):
            self.assertTrue(zww.is_sleep_phrase(sleep_p), f"Missed sleep phrase: {sleep_p}")

    def test_pure_stdlib_and_safety_flags(self) -> None:
        res = ec.ear_canal_transduce()
        for key in ("medical_device_cleared", "neural_implant_interface_cleared", "clinical_action_authorized", "cure_claim", "sentience_claimed", "executed"):
            self.assertIs(res["safety"][key], False)
            self.assertIs(res["bci_benchtop_frame"][key], False)
        self.assertEqual(res["safety"]["tokens_used"], 0)
        self.assertEqual(res["bci_benchtop_frame"]["channel_count"], 32)
        self.assertEqual(len(res["bci_benchtop_frame"]["channel_rates_hz"]), 32)
        self.assertEqual(res["recognition"]["style_id"], "QUIET_LISTENING_IDLE")

    def test_all_five_favorite_presets_classify_cleanly(self) -> None:
        expected = {
            "whale": "WHALE_SONG_OCEANIC",
            "muscle_car": "AMERICAN_MUSCLE_CAR_V8",
            "tom_cruise": "TOM_CRUISE_ACTION_CINEMA",
            "sign_language": "SIGN_LANGUAGE_CROSS_MODAL",
            "storytelling": "WARM_STORYTELLING_SPEECH",
        }
        for preset, exp_style in expected.items():
            data = ec.synthesize_preset(preset)
            res = ec.ear_canal_transduce(
                samples=data["samples"],
                sample_rate=data["sample_rate"],
                hand_sign=data["hand_sign"],
                eye_vision=data["eye_vision"],
                mouth_state=data["mouth_state"],
            )
            self.assertEqual(res["recognition"]["style_id"], exp_style, f"Preset {preset} misclassified: {res['recognition']}")
            self.assertGreaterEqual(res["recognition"]["confidence"], 0.70)
            frame = res["bci_benchtop_frame"]
            self.assertEqual(len(frame["channel_rates_hz"]), 32)
            self.assertTrue(all(0.0 <= r <= 120.0 for r in frame["channel_rates_hz"]))
            self.assertEqual(len(frame["frame_sha256"]), 64)

    def test_sign_language_hand_eye_vision_mouth_coordination(self) -> None:
        res = ec.ear_canal_transduce(
            samples=[0.0] * 1600,
            hand_sign={"velocity": 0.9, "spatial_height": 0.8, "symmetry": 0.75, "gloss": "LOVE-WHALES"},
            eye_vision={"gaze_lock": 0.95, "eyebrow_raise": 0.88, "scene_salience": 0.9},
            mouth_state={"jaw_open": 0.55, "lip_round": 0.72},
        )
        coord = res["hand_eye_vision_mouth"]
        self.assertEqual(coord["sign_gloss"], "LOVE-WHALES")
        self.assertEqual(coord["prosody"], "QUESTION_RISING_BROW")
        self.assertEqual(coord["mouth_viseme"], "ROUNDED_OO")
        self.assertEqual(res["recognition"]["dominant_modality"], "hand_vision_mouth")

    def test_cad_artifacts_watertight_and_hygiene(self) -> None:
        cad_dir = ROOT / "cad"
        manifest = json.loads((cad_dir / "cad_manifest.json").read_text(encoding="utf-8"))
        topo = manifest["topology"]
        self.assertTrue(topo["watertight_manifold"])
        self.assertEqual(topo["open_edges"], 0)
        self.assertEqual(topo["non_manifold_edges"], 0)
        self.assertEqual(topo["degenerate_tris"], 0)
        self.assertGreater(topo["volume_cm3"], 20.0)

        stl_bytes = (cad_dir / "zoe_acoustic_horn.stl").read_bytes()
        n_tris = struct.unpack("<I", stl_bytes[80:84])[0]
        self.assertEqual(len(stl_bytes), 84 + n_tris * 50)

        dxf_txt = (cad_dir / "zoe_acoustic_horn.dxf").read_text(encoding="utf-8")
        self.assertIn("AC1009", dxf_txt)
        self.assertIn("EOF", dxf_txt)

        # Repo hygiene: zero .md files, zero private home-dir leaks, zero autoplay attrs/CDNs in HTML
        self.assertEqual(list(ROOT.rglob("*.md")), [])
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertNotRegex(html, r"(?i)<(audio|video)[^>]*\bautoplay\b")
        private_prefix = "/" + "home/" + "cowboy"
        self.assertNotIn(private_prefix, html)
        self.assertNotRegex(html, r"<(script|link)[^>]+https?://")


if __name__ == "__main__":
    unittest.main()
