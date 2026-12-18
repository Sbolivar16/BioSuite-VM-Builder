#!/usr/bin/env python3
"""Empaquetador OVF 1.0 / OVA compatible con Oracle VM VirtualBox 7.x (Windows/Linux/macOS).

Convierte una imagen de disco raw (o usa un VMDK streamOptimized ya convertido),
genera un descriptor OVF 1.0 válido con sección <vbox:Machine> (VMSVGA, AHCI SATA,
NAT Intel 82540EM, portapapeles bidireccional, USB y audio), calcula el manifiesto
SHA256 (.mf) y empaqueta el archivo .ova en formato TAR USTAR con .ovf en primer lugar.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import tarfile
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape


OVF_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<Envelope ovf:version="1.0" xml:lang="en-US"
  xmlns="http://schemas.dmtf.org/ovf/envelope/1"
  xmlns:ovf="http://schemas.dmtf.org/ovf/envelope/1"
  xmlns:rasd="http://schemas.dmtf.org/wbem/wscim/1/cim-schema/2/CIM_ResourceAllocationSettingData"
  xmlns:vssd="http://schemas.dmtf.org/wbem/wscim/1/cim-schema/2/CIM_VirtualSystemSettingData"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xmlns:vbox="http://www.virtualbox.org/ovf/machine">
  <References>
    <File ovf:id="file1" ovf:href="{vmdk_name}" ovf:size="{vmdk_size}"/>
  </References>
  <DiskSection>
    <Info>Lista de discos virtuales usados en el paquete</Info>
    <Disk ovf:capacity="{disk_capacity_bytes}" ovf:capacityAllocationUnits="byte"
      ovf:diskId="vmdisk1" ovf:fileRef="file1"
      ovf:format="http://www.vmware.com/interfaces/specifications/vmdk.html#streamOptimized"
      ovf:populatedSize="{vmdk_size}"
      vbox:uuid="{disk_uuid}"/>
  </DiskSection>
  <NetworkSection>
    <Info>Redes lógicas usadas en el paquete</Info>
    <Network ovf:name="NAT">
      <Description>Red lógica NAT para acceso a internet desde la máquina virtual</Description>
    </Network>
  </NetworkSection>
  <VirtualSystem ovf:id="{vm_name}">
    <Info>Máquina virtual Linux de Química Computacional (BioSuite)</Info>
    <Name>{vm_name}</Name>
    <AnnotationSection>
      <Info>Descripción del entorno académico</Info>
      <Annotation>{annotation}</Annotation>
    </AnnotationSection>
    <OperatingSystemSection ovf:id="94" vbox:ostype="Ubuntu_64">
      <Info>Ubuntu 24.04 LTS (64-bit)</Info>
      <Description>Ubuntu 24.04 LTS (64-bit)</Description>
    </OperatingSystemSection>
    <VirtualHardwareSection>
      <Info>Hardware virtual requerido por la máquina virtual</Info>
      <System>
        <vssd:ElementName>Virtual Hardware Family</vssd:ElementName>
        <vssd:InstanceID>0</vssd:InstanceID>
        <vssd:VirtualSystemIdentifier>{vm_name}</vssd:VirtualSystemIdentifier>
        <vssd:VirtualSystemType>virtualbox-2.2</vssd:VirtualSystemType>
      </System>
      <Item>
        <rasd:Caption>{cpus} virtual CPU</rasd:Caption>
        <rasd:Description>Número de procesadores virtuales</rasd:Description>
        <rasd:ElementName>{cpus} virtual CPU</rasd:ElementName>
        <rasd:InstanceID>1</rasd:InstanceID>
        <rasd:ResourceType>3</rasd:ResourceType>
        <rasd:VirtualQuantity>{cpus}</rasd:VirtualQuantity>
      </Item>
      <Item>
        <rasd:AllocationUnits>MegaBytes</rasd:AllocationUnits>
        <rasd:Caption>{ram_mb} MB of memory</rasd:Caption>
        <rasd:Description>Memoria RAM asignada</rasd:Description>
        <rasd:ElementName>{ram_mb} MB of memory</rasd:ElementName>
        <rasd:InstanceID>2</rasd:InstanceID>
        <rasd:ResourceType>4</rasd:ResourceType>
        <rasd:VirtualQuantity>{ram_mb}</rasd:VirtualQuantity>
      </Item>
      <Item>
        <rasd:Address>0</rasd:Address>
        <rasd:Caption>sataController0</rasd:Caption>
        <rasd:Description>SATA Controller</rasd:Description>
        <rasd:ElementName>sataController0</rasd:ElementName>
        <rasd:InstanceID>3</rasd:InstanceID>
        <rasd:ResourceSubType>AHCI</rasd:ResourceSubType>
        <rasd:ResourceType>20</rasd:ResourceType>
      </Item>
      <Item>
        <rasd:AddressOnParent>0</rasd:AddressOnParent>
        <rasd:Caption>disk1</rasd:Caption>
        <rasd:Description>Disco del sistema Ubuntu 24.04 LTS</rasd:Description>
        <rasd:ElementName>disk1</rasd:ElementName>
        <rasd:HostResource>/disk/vmdisk1</rasd:HostResource>
        <rasd:InstanceID>4</rasd:InstanceID>
        <rasd:Parent>3</rasd:Parent>
        <rasd:ResourceType>17</rasd:ResourceType>
      </Item>
      <Item>
        <rasd:AutomaticAllocation>true</rasd:AutomaticAllocation>
        <rasd:Caption>Ethernet adapter on 'NAT'</rasd:Caption>
        <rasd:Connection>NAT</rasd:Connection>
        <rasd:ElementName>Ethernet adapter on 'NAT'</rasd:ElementName>
        <rasd:InstanceID>5</rasd:InstanceID>
        <rasd:ResourceSubType>E1000</rasd:ResourceSubType>
        <rasd:ResourceType>10</rasd:ResourceType>
      </Item>
      <Item>
        <rasd:Address>0</rasd:Address>
        <rasd:Caption>usb</rasd:Caption>
        <rasd:Description>USB Controller</rasd:Description>
        <rasd:ElementName>usb</rasd:ElementName>
        <rasd:InstanceID>6</rasd:InstanceID>
        <rasd:ResourceType>23</rasd:ResourceType>
      </Item>
    </VirtualHardwareSection>
    <vbox:Machine ovf:required="false" version="1.19-linux" uuid="{{{machine_uuid}}}" name="{vm_name}" OSType="Ubuntu_64" snapshotFolder="Snapshots" xmlns="http://www.virtualbox.org/ovf/machine">
      <ovf:Info>Configuración extendida de Oracle VM VirtualBox</ovf:Info>
      <Hardware>
        <CPU count="{cpus}">
          <PAE enabled="true"/>
          <LongMode enabled="true"/>
          <X2APIC enabled="true"/>
          <HardwareVirtExLargePages enabled="false"/>
        </CPU>
        <Memory RAMSize="{ram_mb}"/>
        <HID Pointing="USBTablet"/>
        <Display controller="VMSVGA" VRAMSize="{vram_mb}" accelerate3D="false"/>
        <BIOS>
          <IOAPIC enabled="true"/>
          <SmbiosUuidLittleEndian enabled="true"/>
        </BIOS>
        <USB>
          <Controllers>
            <Controller name="OHCI" type="OHCI"/>
          </Controllers>
        </USB>
        <Network>
          <Adapter slot="0" enabled="true" type="82540EM">
            <NAT/>
          </Adapter>
        </Network>
        <AudioAdapter driver="Default" enabled="true" enabledOut="true"/>
        <Clipboard mode="Bidirectional"/>
        <DragAndDrop mode="Bidirectional"/>
        <RTC localOrUTC="UTC"/>
      </Hardware>
      <StorageControllers>
        <StorageController name="SATA" type="AHCI" PortCount="2" useHostIOCache="false" Bootable="true">
          <AttachedDevice type="HardDisk" hotpluggable="false" port="0" device="0">
            <Image uuid="{{{disk_uuid}}}"/>
          </AttachedDevice>
        </StorageController>
      </StorageControllers>
    </vbox:Machine>
  </VirtualSystem>
</Envelope>
"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def convert_raw_to_stream_vmdk(raw_path: Path, vmdk_path: Path) -> None:
    cmd = [
        "qemu-img",
        "convert",
        "-p",
        "-f",
        "raw",
        "-O",
        "vmdk",
        "-o",
        "subformat=streamOptimized,adapter_type=lsilogic,compat6",
        str(raw_path),
        str(vmdk_path),
    ]
    subprocess.run(cmd, check=True)


def render_ovf(
    vm_name: str,
    vmdk_name: str,
    vmdk_size: int,
    disk_capacity_bytes: int,
    cpus: int,
    ram_mb: int,
    vram_mb: int,
    annotation: str,
    disk_uuid: str | None = None,
    machine_uuid: str | None = None,
) -> str:
    d_uuid = disk_uuid or str(uuid.uuid4())
    m_uuid = machine_uuid or str(uuid.uuid4())
    xml_text = OVF_TEMPLATE.format(
        vm_name=escape(vm_name),
        vmdk_name=escape(vmdk_name),
        vmdk_size=vmdk_size,
        disk_capacity_bytes=disk_capacity_bytes,
        cpus=cpus,
        ram_mb=ram_mb,
        vram_mb=vram_mb,
        annotation=escape(annotation),
        disk_uuid=d_uuid,
        machine_uuid=m_uuid,
    )
    # Validar XML bien formado antes de escribir
    ET.fromstring(xml_text.encode("utf-8"))
    return xml_text


def build_ova(
    output_ova: Path,
    vm_name: str,
    disk_capacity_bytes: int,
    cpus: int = 4,
    ram_mb: int = 4096,
    vram_mb: int = 128,
    raw_disk: Path | None = None,
    vmdk_disk: Path | None = None,
    annotation: str = "",
) -> Path:
    work_dir = output_ova.parent
    work_dir.mkdir(parents=True, exist_ok=True)

    vmdk_name = f"{vm_name}-disk001.vmdk"
    vmdk_path = work_dir / vmdk_name
    ovf_name = f"{vm_name}.ovf"
    ovf_path = work_dir / ovf_name
    mf_name = f"{vm_name}.mf"
    mf_path = work_dir / mf_name

    if vmdk_disk is not None:
        if vmdk_disk.resolve() != vmdk_path.resolve():
            vmdk_path.write_bytes(vmdk_disk.read_bytes())
    elif raw_disk is not None:
        convert_raw_to_stream_vmdk(raw_disk, vmdk_path)
    else:
        raise ValueError("Debes especificar --raw-disk o --vmdk-disk.")

    vmdk_size = vmdk_path.stat().st_size
    if not annotation:
        annotation = (
            "BioSuite Linux (Ubuntu 24.04 LTS x86_64) — KhemSAR, Suite de Docking Molecular "
            "(BioDock Lab 3D, AutoDock Vina, Meeko, BindView, Notebooks), MD-Prep Studio, "
            "OncoScout AI, ProtNexus AI, PyMOL y asistente UCSF ChimeraX. "
            "Usuario: estudiante | Contraseña: ver guía del curso."
        )

    ovf_xml = render_ovf(
        vm_name=vm_name,
        vmdk_name=vmdk_name,
        vmdk_size=vmdk_size,
        disk_capacity_bytes=disk_capacity_bytes,
        cpus=cpus,
        ram_mb=ram_mb,
        vram_mb=vram_mb,
        annotation=annotation,
    )
    ovf_path.write_text(ovf_xml, encoding="utf-8")

    # Manifiesto SHA256 exigido por la especificación OVF 1.0
    ovf_hash = sha256_file(ovf_path)
    vmdk_hash = sha256_file(vmdk_path)
    mf_content = f"SHA256({ovf_name})= {ovf_hash}\nSHA256({vmdk_name})= {vmdk_hash}\n"
    mf_path.write_text(mf_content, encoding="utf-8")

    # Empaquetar OVA en formato TAR USTAR (o PAX si el VMDK supera 8 GB) con .ovf en primer lugar
    tar_fmt = tarfile.USTAR_FORMAT if vmdk_size < 8_000_000_000 else tarfile.PAX_FORMAT
    with tarfile.open(output_ova, mode="w", format=tar_fmt) as tar:
        tar.add(ovf_path, arcname=ovf_name)
        tar.add(mf_path, arcname=mf_name)
        tar.add(vmdk_path, arcname=vmdk_name)

    return output_ova


def main() -> None:
    parser = argparse.ArgumentParser(description="Empaqueta una imagen raw/vmdk en un archivo .ova para VirtualBox.")
    parser.add_argument("--raw-disk", type=Path, help="Ruta de la imagen raw de entrada.")
    parser.add_argument("--vmdk-disk", type=Path, help="Ruta de un VMDK streamOptimized ya existente.")
    parser.add_argument("--output-ova", type=Path, required=True, help="Ruta de salida del archivo .ova.")
    parser.add_argument("--vm-name", default="BioSuite-Linux", help="Nombre de la máquina virtual.")
    parser.add_argument("--disk-size-gb", type=int, default=32, help="Capacidad lógica del disco en GB.")
    parser.add_argument("--cpus", type=int, default=4, help="Cantidad de vCPUs por defecto.")
    parser.add_argument("--ram-mb", type=int, default=4096, help="Memoria RAM por defecto en MB.")
    parser.add_argument("--vram-mb", type=int, default=128, help="Memoria de video VRAM en MB.")
    args = parser.parse_args()

    capacity_bytes = args.disk_size_gb * (1024 ** 3)
    if args.raw_disk is not None and args.raw_disk.exists():
        capacity_bytes = max(capacity_bytes, os.path.getsize(args.raw_disk))

    out = build_ova(
        output_ova=args.output_ova,
        vm_name=args.vm_name,
        disk_capacity_bytes=capacity_bytes,
        cpus=args.cpus,
        ram_mb=args.ram_mb,
        vram_mb=args.vram_mb,
        raw_disk=args.raw_disk,
        vmdk_disk=args.vmdk_disk,
    )
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"OVA generado correctamente: {out} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
