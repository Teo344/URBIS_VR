# Blender – convenciones (empezar después del levantamiento)

- **Escala:** 1 unidad = 1 m. Aplicar rotación y escala (Ctrl+A) antes de exportar.
- **Prefijos:** `LAB_` arquitectura · `MOB_` mobiliario · `INT_` interactivos (objetos separados) · `SEN_` señalética · `COL_` colisiones simplificadas.
- **Pivotes:** puerta en la bisagra, extintor en la base, pulsador al centro.
- **Materiales:** solo Principled BSDF (Base Color, Roughness, Metallic, Normal, Emission). Lo procedural se hornea a textura. Usar pocos materiales compartidos.
- **UV2** sin solapamientos para hornear luz (lightmaps) en Unity.
- **Presupuesto Quest (orientativo):** 300k–500k triángulos en toda la escena, texturas de 1K–2K en atlas.
- **Exportación:** FBX en `export/` con *Apply Transform*, *Forward −Z*, *Up Y*. Un archivo por grupo (`LAB`, `MOB`, `INT`, `SEN`).
- **Fases:** 1) blockout a escala → probar en el visor · 2) modelado final · 3) UV + materiales · 4) exportación.
- El fuego y el humo **no** se modelan aquí: se hacen con partículas en Unity.

## NPC (personas) – MPFB / MakeHuman

- **Herramienta:** extensión MPFB 2.0.18 + paquete `makehuman_system_assets_cc0` (assets CC0).
- **Generar:** `scripts/generar_npcs.py` (Scripting → Run Script). Edita ahí fenotipo, ropa y pelo de cada NPC. Variables: `SOLO = "NPC_05_Brigadista"` regenera uno; `EXPORTAR = True` exporta los FBX.
- **Ajuste del esqueleto:** `detailed_helpers` debe ser **True**; si no, el rig queda genérico y desplazado (rompe Humanoid).
- **NPC-5 Brigadista:** mujer, overol + chaleco naranja reflectivo + casco (generados por script, ya pesados al esqueleto).
- **NPC-4 Docente:** modelo *Teacher_Joe* (Sketchfab, CC BY 4.0, crédito en `07_Documentacion/Creditos_Assets.md`). `scripts/preparar_teacher_joe.py` lo importa, escala y riggea en Blender con el mismo esqueleto `mixamo_unity` (Mixamo rechaza este modelo). Requiere `NPC_03` en escena.
- **NPC-3 + silla de ruedas:** `scripts/preparar_silla_ruedas.py` → `export/MOB_SillaRuedas.fbx` (marco + ruedas traseras con pivote en el eje) y `export/NPC/Anim_Sentado_SillaRuedas.fbx` (pose sentada; en Unity: Humanoid, avatar "Create From This Model": el FBX solo trae la armature y "Copy From Other" falla por jerarquía distinta). Silla de Sketchfab, CC BY 4.0.
- **Fuente:** `blend/NPC_URBIS.blend` · **Export:** `export/NPC/NPC_XX_*.fbx` (un FBX por NPC, texturas incrustadas).
- **Esqueleto:** `mixamo_unity` (huesos `mixamorig:*`) → en Unity *Rig → Humanoid*; animaciones de Mixamo "Without Skin" también como Humanoid.
- **Export FBX:** Armature + Mesh (sin la malla `.body`), Add Leaf Bones **off**, Only Deform Bones **on**, Forward −Z, Up Y, sin animación. **El rig se gira 180° solo al exportar** para que en Unity mire a +Z (MakeHuman mira a −Y en Blender; cambiar `axis_forward` no sirve porque Unity deshace la conversión de ejes).
- **Edad:** usar ≥ 0.45 para adultos (por debajo el cuerpo se ve adolescente).
- **Optimización Quest:** `scripts/optimizar_npcs.py` agrega Decimate "LOD_VR" (no destructivo) al cuerpo base, zapatos, overol, chaleco y docente, y reexporta los 5 FBX (`blender -b blend/NPC_URBIS.blend --python scripts/optimizar_npcs.py`). 146k → 93k tris. Volver a correrlo después de regenerar un NPC.
- **Presupuesto:** ~30k triángulos por NPC (5 NPC ≈ 150k). Si la escena excede el presupuesto de Quest, optimizar (borrar caras ocultas bajo la ropa / Decimate) o usar LOD.

## Piso del edificio (aulas + pasillo + baños + oficina + salida)

- **Fuente:** `blend/Piso_Edificio.blend`, generado por `scripts/build_piso.py` (⚠ el script hace *factory reset*: córrelo en un Blender vacío, no con otro .blend abierto). `scripts/render_piso.py` genera las vistas en `previews/piso/`.
- **Plano base:** `referencias/plano_piso/` (unidades relativas, no metros).
- **Export:** `export/Piso/Piso_Edificio_Unity.fbx` (piso completo) + `export/Piso/assets_fbx/SM_*.fbx` (muebles sueltos, pivote en la base). Config: *Apply Transform* (bake_space_transform), `FBX_SCALE_ALL`, Forward −Z, Up Y.
- **Unity:** `Assets/URBIS/Modelos/Edificio/` · escena `Assets/URBIS/Escenas/Piso_Edificio.unity`. Importador: Rig *None*, sin animación, *Generate Lightmap UVs* on, *Bake Axis Conversion* off (ya viene aplicado).
- **Optimizado para Quest (30/11/2026):** teclado = 2 cajas (antes 75 teclas), mouse esfera 8×5, patas de silla y botón CPU como cajas, luminaria con 4 lamas. Piso: 213k → 64k tris. Mantener este nivel de detalle en assets repetidos (cada tri se multiplica ×114).
- **Regenerar:** `LAB_OUT=<carpeta> blender --background --factory-startup --python scripts/build_piso.py` y copiar la salida a `blend/` y `export/Piso/`.
- **Versión 2 (05/12/2026, equipo):** agrega la oficina del laboratorio (tabiques de vidrio, archivador, gabinete, impresora) y la puerta de salida de vidrio con exterior. Se fusionó con la optimización anterior (`git merge-file`), sin conflictos: 82 854 tris. **Si el equipo vuelve a editar `build_piso.py`, partir de la versión de este repositorio** (la que tiene la optimización), no de una copia antigua.
- **En Unity tras regenerar:** el FBX se reemplaza con el mismo nombre y la escena conserva colliders, teletransporte y objetos colocados. Solo los objetos nuevos necesitan colisión/estático/teletransporte, y hay que volver a hornear luz y oclusión.
