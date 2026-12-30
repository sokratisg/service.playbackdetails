"""Build the Kodi repository and service ZIPs for a GitHub release."""

import hashlib
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile


ROOT = Path(__file__).resolve().parent
FILES = {
    "service.playbackdetails": (
        "addon.xml", "service.py", "resources/settings.xml",
        "resources/language/resource.language.en_gb/strings.po",
    ),
    "repository.playbackdetails": ("addon.xml",),
}


def checksum(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_name(path.name + ".sha256").write_text(digest + "\n", encoding="ascii")


def build(dest, tag=None):
    manifests = {name: ET.parse(ROOT / name / "addon.xml").getroot() for name in FILES}
    version = manifests["service.playbackdetails"].attrib["version"]
    if tag is not None and tag != f"v{version}":
        raise ValueError(f"Expected service release tag v{version}")

    dest.mkdir(exist_ok=True)
    index = ET.Element("addons")
    for addon_id, filenames in FILES.items():
        folder = ROOT / addon_id
        addon = manifests[addon_id]
        if addon.get("id") != addon_id:
            raise ValueError(f"Unexpected add-on ID in {folder.name}")
        package = dest / f"{addon_id}-{addon.attrib['version']}.zip"
        with zipfile.ZipFile(package, "w") as archive:
            for filename in (*filenames, "LICENSE"):
                # A fixed timestamp keeps release checksums reproducible.
                entry = zipfile.ZipInfo(f"{addon_id}/{filename}")
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                source = ROOT if filename == "LICENSE" else folder
                archive.writestr(entry, (source / filename).read_bytes())
        checksum(package)

        # Only the index needs a path. GitHub stores each asset under its release tag.
        metadata = addon.find("extension[@point='xbmc.addon.metadata']")
        ET.SubElement(metadata, "path").text = f"v{version}/{package.name}"
        index.append(addon)

    catalogue = dest / "addons.xml"
    ET.indent(index)
    ET.ElementTree(index).write(catalogue, encoding="utf-8", xml_declaration=True)
    checksum(catalogue)


if __name__ == "__main__":
    build(ROOT / "dist", *sys.argv[1:])
