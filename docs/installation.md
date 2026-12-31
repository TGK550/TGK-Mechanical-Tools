# Installation · Instalación

## English

Get `tgk_mechanical_tools-1.0.0.zip` and the matching `.zip.sha256` file from the [release](https://github.com/TGK550/TGK-Mechanical-Tools/releases/tag/v1.0.0). GitHub's automatic source archives contain the full development tree. The smaller extension ZIP contains a manifest at its root.

Compare the 64 hexadecimal digits in the checksum with the result of one command from the download directory.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath ./tgk_mechanical_tools-1.0.0.zip
```

```sh
sha256sum -c tgk_mechanical_tools-1.0.0.zip.sha256
```

1. Use Blender 5.3.1. Open **Edit → Preferences → Add-ons** and choose **Install from Disk** in the upper-right menu. You can also use the menu in **Get Extensions**.
2. Choose the intact release ZIP and install locally. Enable **TGK Mechanical Tools** if it is unchecked. The file permission supports local report export.
3. In Object Mode, stop playback, enter the 3D Viewport and press **N**. Select the vertical **TGK Mechanical Tools** tab. Widen the sidebar if labels are clipped.
4. Select a default cube and run **Assembly**. A single cube should have 8 vertices and 12 triangles. Try the [examples](../examples/README.md) for a multi-part check.
5. To remove the extension, finish or cancel any scan, export reports to keep, then disable it and use **Uninstall** in Preferences. Exported files remain in their chosen folder.

If Blender cannot find the manifest, verify that you selected the release asset. From a source checkout you can [build a package locally](development.md). Global preferences and network access require no changes.

## Español mexicano

Descarga `tgk_mechanical_tools-1.0.0.zip` y `tgk_mechanical_tools-1.0.0.zip.sha256` de la [versión](https://github.com/TGK550/TGK-Mechanical-Tools/releases/tag/v1.0.0). Usa el ZIP instalable que contiene el manifiesto en la raíz. Los archivos automáticos de código fuente incluyen todo el proyecto. Compara los 64 dígitos del archivo de verificación con el resultado del comando de PowerShell de arriba.

1. En Blender 5.3.1 abre **Editar → Preferencias → Complementos**. En el menú superior derecho selecciona **Instalar desde disco**. También puedes usar el menú de **Obtener extensiones**.
2. Selecciona el ZIP comprimido y activa **TGK Mechanical Tools**. El permiso de archivos permite guardar informes locales.
3. En modo Objeto detén la reproducción y presiona **N** en la vista 3D. Abre **TGK Mechanical Tools**. Amplía el panel lateral si se recortan las etiquetas.
4. Selecciona el cubo inicial y ejecuta **Ensamblaje**. Debes ver 8 vértices y 12 triángulos. Prueba los [ejemplos](../examples/README.md) con varias piezas.
5. Para desinstalar, termina o cancela el análisis, guarda los informes que quieras conservar, desactiva la extensión y elige **Desinstalar** en Preferencias. Los informes exportados permanecen en su carpeta.
