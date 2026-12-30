import hashlib
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from package import ROOT, build


class PackageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name)

    def test_release_tag_must_match_service(self):
        with self.assertRaises(ValueError):
            build(self.dest, "v999.999.999")
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_kodi_repository(self):
        service = "service.playbackdetails"
        repo = "repository.playbackdetails"
        version = ET.parse(ROOT / service / "addon.xml").getroot().attrib["version"]
        tag = f"v{version}"
        build(self.dest, tag)
        index = ET.parse(self.dest / "addons.xml").getroot()
        self.assertEqual(index.tag, "addons")
        self.assertCountEqual([e.get("id") for e in index], [service, repo])
        config = index.find(f"addon[@id='{repo}']/extension[@point='xbmc.addon.repository']/dir")
        base = "https://github.com/sokratisg/service.playbackdetails/releases/"
        info = base + "latest/download/addons.xml"
        self.assertEqual(config.findtext("info"), info)
        self.assertEqual(config.findtext("checksum"), info + ".sha256")
        self.assertEqual(config.find("checksum").get("verify"), "sha256")
        self.assertEqual(config.findtext("datadir"), base + "download/")
        self.assertEqual(config.findtext("hashes"), "sha256")
        self.assertEqual(index.find(f"addon[@id='{service}']/extension[@point='xbmc.service']").get("library"), "service.py")

        for addon in index:
            addon_id = addon.attrib["id"]
            self.assertEqual(addon.findtext("extension/license"), "LicenseRef-MITNC-1.0")
            filename = f"{addon_id}-{addon.attrib['version']}.zip"
            self.assertEqual(addon.findtext("extension/path"), f"{tag}/{filename}")
            with zipfile.ZipFile(self.dest / filename) as archive:
                files = [f"{addon_id}/addon.xml", f"{addon_id}/LICENSE"]
                if addon_id == service:
                    files.extend([
                        f"{addon_id}/service.py",
                        f"{addon_id}/resources/settings.xml",
                        f"{addon_id}/resources/language/resource.language.en_gb/strings.po",
                    ])
                self.assertCountEqual(archive.namelist(), files)
                for path in files:
                    source = ROOT / "LICENSE" if path.endswith("/LICENSE") else ROOT / path
                    self.assertEqual(archive.read(path), source.read_bytes())
        for path in self.dest.iterdir():
            if path.suffix in (".xml", ".zip"):
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertEqual((self.dest / (path.name + ".sha256")).read_text().strip(), digest)
