import hashlib
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import pack_ova  # noqa: E402


class TestPackOva(unittest.TestCase):
    def test_build_ova_structure_xml_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            fake_vmdk = tmp_dir / "source.vmdk"
            fake_vmdk.write_bytes(b"KDMV" + b"\x00" * 4096)

            out_ova = tmp_dir / "out" / "BioSuite-Linux.ova"
            result = pack_ova.build_ova(
                output_ova=out_ova,
                vm_name="BioSuite-Linux",
                disk_capacity_bytes=32 * (1024 ** 3),
                cpus=4,
                ram_mb=4096,
                vram_mb=128,
                vmdk_disk=fake_vmdk,
            )

            self.assertTrue(result.exists())

            with tarfile.open(result, "r") as tar:
                names = tar.getnames()
                # Regla OVF 1.0: el .ovf debe ir SIEMPRE en primer lugar
                self.assertEqual(names[0], "BioSuite-Linux.ovf")
                self.assertIn("BioSuite-Linux.mf", names)
                self.assertIn("BioSuite-Linux-disk001.vmdk", names)

                ovf_bytes = tar.extractfile("BioSuite-Linux.ovf").read()
                mf_text = tar.extractfile("BioSuite-Linux.mf").read().decode("utf-8")
                vmdk_bytes = tar.extractfile("BioSuite-Linux-disk001.vmdk").read()

            # Validar XML OVF y coincidencia exacta de UUID entre Disk y vbox:Machine
            root = ET.fromstring(ovf_bytes)
            ns = {
                "ovf": "http://schemas.dmtf.org/ovf/envelope/1",
                "vbox": "http://www.virtualbox.org/ovf/machine",
            }
            disk_el = root.find(".//ovf:DiskSection/ovf:Disk", ns)
            self.assertIsNotNone(disk_el)
            disk_uuid = disk_el.attrib["{http://www.virtualbox.org/ovf/machine}uuid"]

            vbox_machine = root.find(".//vbox:Machine", ns)
            self.assertIsNotNone(vbox_machine)
            self.assertEqual(vbox_machine.attrib["OSType"], "Ubuntu_64")

            image_el = vbox_machine.find(".//vbox:Image", ns)
            self.assertIsNotNone(image_el)
            self.assertEqual(image_el.attrib["uuid"], f"{{{disk_uuid}}}")

            display_el = vbox_machine.find(".//vbox:Display", ns)
            self.assertIsNotNone(display_el)
            self.assertEqual(display_el.attrib["controller"], "VMSVGA")

            # Verificar hashes SHA256 del manifiesto
            expected_ovf_sha = hashlib.sha256(ovf_bytes).hexdigest()
            expected_vmdk_sha = hashlib.sha256(vmdk_bytes).hexdigest()
            self.assertIn(f"SHA256(BioSuite-Linux.ovf)= {expected_ovf_sha}", mf_text)
            self.assertIn(f"SHA256(BioSuite-Linux-disk001.vmdk)= {expected_vmdk_sha}", mf_text)


if __name__ == "__main__":
    unittest.main()
