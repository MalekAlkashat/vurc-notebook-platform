"""Photo originals remain evidence; normalized previews are independently verified."""

import base64
from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from notebook_workflow.common import WorkflowError
from notebook_workflow.media import photo_preview
from notebook_workflow.store import Store
from notebook_workflow.backup import BackupManager, restore_snapshot, verify_snapshot
from notebook_poc.contracts import validate_edition


def image_bytes(format, *, mode="RGB", size=(96, 64), color="red", **options):
    output = BytesIO()
    Image.new(mode, size, color).save(output, format=format, **options)
    return output.getvalue()


class PhotoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = Store(self.root / "data")
        self.member = self.store.create_member({"display_name": "Fictional photo writer"})["member_id"]

    def upload(self, format, **options):
        original = image_bytes(format, **options)
        asset = self.store.create_asset({"member_id": self.member, "filename": "fictional." + format.lower(),
                "caption": "Fictional photo conversion check", "content_base64": base64.b64encode(original).decode()})
        return asset, original

    def test_supported_still_formats_keep_exact_originals_and_create_jpeg(self):
        for format in ("JPEG", "PNG", "HEIF", "WEBP", "AVIF", "TIFF", "BMP", "GIF"):
            with self.subTest(format=format):
                asset, original = self.upload(format)
                self.assertEqual(self.store.asset_file(asset["asset_id"])[0].read_bytes(), original)
                path, _ = self.store.asset_file(asset["asset_id"], preview=True)
                with Image.open(path) as image:
                    self.assertEqual(image.format, "JPEG")
                    self.assertEqual(image.mode, "RGB")
                    self.assertEqual(image.size, (96, 64))
                    self.assertEqual(image.getexif(), {})

    def test_orientation_size_transparency_and_metadata(self):
        exif = Image.Exif()
        exif[274] = 6  # Phone portrait orientation stored on landscape pixels.
        exif[270] = "Private original metadata"
        source = image_bytes("JPEG", size=(3200, 1600), exif=exif)
        _, _, converted = photo_preview(source)
        with Image.open(BytesIO(converted)) as preview:
            self.assertEqual(preview.size, (1280, 2560))
            self.assertEqual(preview.getexif(), {})
        self.assertIn(b"Private original metadata", source)
        self.assertNotIn(b"Private original metadata", converted)
        _, _, converted = photo_preview(image_bytes("PNG", mode="RGBA", color=(0, 0, 0, 0)))
        with Image.open(BytesIO(converted)) as preview:
            self.assertEqual(preview.getpixel((20, 20)), (255, 255, 255))

    def test_broken_animated_and_oversized_images_do_not_create_assets(self):
        output = BytesIO()
        first = Image.new("RGB", (20, 20), "red")
        first.save(output, "GIF", save_all=True, append_images=[Image.new("RGB", (20, 20), "blue")])
        for content in (b"not an image", image_bytes("JPEG")[:-30], output.getvalue(), image_bytes("PNG", size=(20001, 1))):
            with self.subTest(length=len(content)), self.assertRaises(WorkflowError):
                self.store.create_asset({"member_id": self.member, "filename": "broken.gif", "content_base64": base64.b64encode(content).decode()})
        self.assertEqual(self.store.state()["assets"], [])

    def test_edition_pins_preview_and_restore_preserves_both_files(self):
        asset, original = self.upload("HEIF")
        issue = self.store.create_issue({"member_id": self.member, "title": "Fictional photo test", "purpose": "Preserve both representations."})
        self.store.create_entry({"member_id": self.member, "primary_issue": issue["issue_id"], "title": "Fictional observation",
            "entry_type": "update", "body": "Original fictional wording.", "work_date": "2026-11-20", "time_label": "20 November",
            "assets": [asset["asset_id"]]})
        job = self.store.create_job("edition", {"member_id": self.member, "label": "Fictional image edition"})
        import json
        snapshot = self.store.root / "jobs" / job["job_id"] / "input"
        bundle = json.loads((snapshot / "bundle.json").read_text(encoding="utf-8"))
        self.assertTrue(validate_edition(bundle, job["edition_id"], snapshot)["ok"])
        preview = self.store.asset_file(asset["asset_id"], preview=True)[0].read_bytes()
        manager = BackupManager(self.store, self.root / "backups")
        self.addCleanup(manager.stop)
        status = manager.run()
        self.assertIsNone(status["error"])
        backup = self.root / "backups" / status["snapshot"]
        verify_snapshot(backup)
        restore_snapshot(backup, self.root / "restored", active_dir=self.store.root)
        restored = Store(self.root / "restored")
        self.assertEqual(restored.asset_file(asset["asset_id"])[0].read_bytes(), original)
        self.assertEqual(restored.asset_file(asset["asset_id"], preview=True)[0].read_bytes(), preview)
        (snapshot / asset["preview"]["path"]).write_bytes(b"changed preview")
        self.assertFalse(validate_edition(bundle, job["edition_id"], snapshot)["ok"])
