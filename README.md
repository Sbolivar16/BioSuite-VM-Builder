# BioSuite-VM-Builder — Generador de Máquina Virtual Linux (`.ova`) en GitHub Actions

Este proyecto construye automáticamente en la nube (mediante **GitHub Actions**, sin instalar VirtualBox ni ocupar espacio en tu PC) un archivo **`.ova`** de **Ubuntu 24.04 LTS (`x86_64`)** listo para importar en **Oracle VM VirtualBox para Windows**.

Al encender la máquina virtual, los estudiantes entran automáticamente al escritorio y solo deben hacer doble clic en el icono **`Suite`**.

---

## ¿Qué incluye la máquina virtual `.ova`?

### 1. Interfaz gráfica `Suite` (icono en el escritorio)
Un panel gráfico local (`http://127.0.0.1:8700`) que enciende cada herramienta bajo demanda (para ahorrar memoria RAM en los computadores Windows de los estudiantes):

- **Plataformas principales:**
  - **KhemSAR** (`:8765`) — QSAR/SAR, Tutor IA y diseño *de novo* (`Sbolivar16/KhemSAR`)
  - **MD-Prep Studio** (`:8501`) — Preparación de complejos proteína–ligando para GROMACS con AmberTools, ACPYPE, PDBFixer, OpenMM, RDKit y OpenBabel (`Sbolivar16/MD-Prep-Studio`)
  - **OncoScout AI** (`:8512`) — Cribado QSAR oncológico en 45 líneas celulares y 30 blancos PDB (`Sbolivar16/OncoScout-AI`)
  - **ProtNexus AI** (`:8045`) — Redes PPI estilo Cytoscape y docking estructural 3D (`Sbolivar16/ProtNexus-AI`)
- **Suite de Docking Molecular:**
  - **BioDock Lab 3D** (`:8780`) — Laboratorio virtual interactivo 3D (`Sbolivar16/BioDock-Lab-3D`)
  - **JupyterLab — Suite de Docking** (`:8888`) con los 4 repositorios clonados en `~/Docking_Notebooks/`:
    - `Docking-Suite-Multimotor-Colab`
    - `MolecularDocking`
    - `TargetScout-PDB-Colab`
    - `BindView-Batch-Colab`
  - **Motores locales CLI y Python preinstalados:** AutoDock Vina (`vina`), OpenBabel (`obabel`), Meeko (`meeko`), RDKit, BindView (`bindview`), PDB2PQR, PROPKA, ProLIF, py3Dmol y GROMACS (`gmx`).
- **Visualización Molecular 3D:**
  - **PyMOL Open-Source** preinstalado y listo para usar.
  - **UCSF ChimeraX** con asistente guiado de 1 clic: respeta la licencia académica de UCSF (que prohíbe redistribuir el binario dentro de una VM compartida) abriendo la descarga oficial para aceptar la licencia e instalando automáticamente el `.deb` elegido.

---

## Cómo generar el archivo `.ova` en GitHub Actions (sin instalar nada en tu Mac)

### Paso 1: Sube esta carpeta a un repositorio en tu GitHub
Crea un repositorio nuevo en tu cuenta `https://github.com/Sbolivar16` (por ejemplo, `BioSuite-VM-Builder`) y sube esta carpeta:

```bash
cd /Users/santiago/Documents/Gemini/BioSuite-VM-Builder
git init -b main
git add .
git commit -m "Initial BioSuite Linux OVA builder"
git remote add origin https://github.com/Sbolivar16/BioSuite-VM-Builder.git
git push -u origin main
```

### Paso 2: Ejecuta la construcción en la nube
1. Entra a tu repositorio en GitHub → pestaña **Actions**.
2. Selecciona el workflow **Build BioSuite Linux OVA (VirtualBox)**.
3. Haz clic en **Run workflow** (puedes dejar los valores por defecto: `BioSuite-Linux`, disco `32 GB`, RAM `4096 MB`, `4 CPUs`, usuario `estudiante`, contraseña `suite2026`).
   - *Opcional:* marca **`publish_release`** si quieres que además publique un GitHub Release dividido en partes de 1.9 GB + script `Unir_OVA_Windows.bat` para compartir por enlace público.
4. Espera ~30–45 minutos mientras GitHub construye la VM `x86_64` y empaqueta el `.ova`.

### Paso 3: Descarga el `.ova` y compártelo con tus estudiantes
1. Al finalizar el workflow, entra al resumen de la ejecución.
2. En la sección **Artifacts**, descarga **`BioSuite-Linux-OVA`** (contiene `BioSuite-Linux.ova`, su checksum `.sha256` y `GUIA_ESTUDIANTES.md`).
3. Sube `BioSuite-Linux.ova` junto con `GUIA_ESTUDIANTES.md` a Google Drive, OneDrive o al campus virtual de tu universidad.

---

## Credenciales por defecto dentro de la VM
- **Usuario:** `estudiante` (inicio de sesión automático activado)
- **Contraseña (`sudo`):** `suite2026` (personalizable al lanzar el workflow)
