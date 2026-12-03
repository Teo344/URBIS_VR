# Assets externos (Unity Asset Store) – no están en Git

La licencia estándar de la Asset Store permite usarlos en el simulador y en los ejecutables, pero **no redistribuirlos**
en un repositorio público. Por eso sus carpetas están en `.gitignore` y cada integrante debe descargarlos.

| Asset | Carpeta | Uso en URBIS VR |
|---|---|---|
| [Fire Extinguisher Realistic](https://assetstore.unity.com/packages/3d/props/fire-extinguisher-realistic-230711) – AK STUDIO ART (gratis) | `Assets/AK STUDIO ART/` | Modelo y texturas de `Prefabs/Interactivos/INT_Extintor_PQS.prefab` |
| Unity Particle Pack – Unity Technologies (gratis, ~200 MB) | `Assets/UnityTechnologies/` | Llamas, chispas y textura de humo de `Prefabs/Efectos/FX_Foco_Incendio_Electrico.prefab` |

> **Particle Pack:** sus materiales de llamas usan *soft particles*, que necesitan la textura de profundidad de la cámara.
> El perfil de Quest (`Mobile_RPAsset`) la tiene desactivada por rendimiento, y con eso las llamas se vuelven **invisibles**.
> Por eso el proyecto usa copias propias sin soft particles en `Materiales/Efectos/M_*_Quest.mat`. Si se agrega otro efecto
> del pack, hay que hacer lo mismo. Al importarlo también reescribe `Assets/TutorialInfo` (archivos de ejemplo de Unity; no afecta).

## Cómo instalarlos
1. En el navegador, con tu cuenta de Unity: **Add to My Assets**.
2. En Unity: **Window → Package Manager → My Assets** → el asset → **Download** → **Import**.
3. Ajustes locales (no se guardan en Git porque viven en la carpeta del asset): en las 4 texturas de
   `AK STUDIO ART/Fire Extinguisher/Models/Fire Extinguisher/` poner **Max Size = 1024**; en *Normal* el tipo
   **Normal map**; en *AO*, *MetallicSmoothness* y *Normal* desmarcar **sRGB**.

Los prefabs y materiales propios (`Assets/URBIS/...`) sí están en Git y apuntan al asset por su GUID: funcionan en
cuanto el asset se importa. El material original del asset usa el shader *Standard* (Built-in) y se ve rosado en URP;
el proyecto usa `Modelos/Extintor/M_Extintor_URP.mat` en su lugar.
