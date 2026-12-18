# Guía de Instalación y Uso — BioSuite Linux (VirtualBox en Windows)

Esta máquina virtual ya trae configurados **KhemSAR**, **MD-Prep Studio**, **OncoScout AI**, **ProtNexus AI**, **BioDock Lab 3D**, los **notebooks y motores de Docking Molecular** (AutoDock Vina, OpenBabel, Meeko, BindView, RDKit, GROMACS) y **PyMOL Open-Source**.

---

## Requisitos en tu PC con Windows
- **Windows 10 o Windows 11 (64 bits)**
- **Memoria RAM:** mínimo 8 GB (recomendado 16 GB)
- **Espacio libre en disco:** al menos 25–35 GB
- **Virtualización activada** (Intel VT-x / AMD-V en BIOS, viene activa en la mayoría de PCs modernos)

---

## Paso 1: Instalar VirtualBox en Windows
1. Descarga **Oracle VM VirtualBox** para Windows desde: https://www.virtualbox.org/wiki/Downloads
2. Ejecuta el instalador y sigue los pasos (Siguiente → Siguiente → Instalar).

---

## Paso 2: Importar el archivo `BioSuite-Linux.ova`
1. Abre **VirtualBox**.
2. En el menú superior, haz clic en **Archivo → Importar servicio virtualizado...** (o haz doble clic directamente sobre `BioSuite-Linux.ova`).
3. Selecciona el archivo **`BioSuite-Linux.ova`** y haz clic en **Siguiente**.
4. *(Opcional)* Si tu PC tiene 16 GB de RAM o más, puedes subir la RAM asignada de `4096 MB` a `6144 MB` o `8192 MB`.
5. Haz clic en **Terminar** y espera unos minutos mientras VirtualBox importa la máquina virtual.

---

## Paso 3: Iniciar y abrir `Suite`
1. Selecciona **`BioSuite-Linux`** en VirtualBox y haz clic en **Iniciar** (flecha verde).
2. La máquina iniciará automáticamente en el escritorio sin pedir contraseña.
   - *(Si alguna herramienta solicita contraseña de administrador `sudo`, usa: **`suite2026`**).*
3. Haz **doble clic en el icono `Suite`** en el escritorio.
4. Se abrirá el panel **Suite de Química Computacional** en Firefox:
   - Haz clic en **Iniciar y abrir** en cualquier plataforma (`KhemSAR`, `MD-Prep Studio`, `OncoScout AI`, `ProtNexus AI`, `BioDock Lab 3D` o `JupyterLab — Suite de Docking`).
   - Cuando termines de usar una plataforma pesada, puedes pulsar **Detener** para liberar RAM.

---

## Paso 4: Instalar UCSF ChimeraX (opcional, 1 clic)
Por licencia académica de UCSF, cada estudiante debe aceptar los términos gratuitos directamente en el sitio oficial:
1. Dentro del panel **Suite**, en la sección **Visualización Molecular 3D**, haz clic en **Instalar ChimeraX**.
2. Se abrirá la página oficial de UCSF ChimeraX: descarga el archivo para **Ubuntu 24.04 (`.deb`)** tras aceptar la licencia académica gratuita.
3. Selecciona el archivo `.deb` descargado en la ventana del asistente e ingresa la contraseña `suite2026`.
4. Al terminar, el botón cambiará automáticamente a **Abrir ChimeraX**.

> **Nota sobre gráficos 3D:** Si ChimeraX o PyMOL se ven lentos en VirtualBox, es normal porque la renderización 3D en máquinas virtuales usa CPU/Mesa. Para moléculas muy grandes puedes usar **PyMOL** o reducir la calidad de sombreado en ChimeraX (`graphics quality low`).
