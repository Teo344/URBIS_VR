using UnityEngine;
using UnityEngine.UI;

namespace URBIS.Menus
{
    [RequireComponent(typeof(Text))]
    public class TextoMenu : MonoBehaviour
    {
        Text etiqueta;
        int tamano;
        Color colorBase;
        [SerializeField] Image pista;
        [SerializeField] RectTransform indicador;
        [SerializeField] Image fondoModo;

        static readonly Color pistaActiva = new Color32(169, 217, 181, 255);
        static readonly Color pistaInactiva = new Color32(210, 223, 213, 255);
        static readonly Color modoActivo = new Color32(248, 255, 246, 255);
        static readonly Color modoInactivo = new Color32(186, 217, 194, 255);

        public void Aplicar(string valor, Preferencias opciones)
        {
            if (!etiqueta)
            {
                etiqueta = GetComponent<Text>();
                tamano = etiqueta.fontSize;
                colorBase = etiqueta.color;
            }
            if (valor != null) etiqueta.text = valor;
            if (pista && indicador)
            {
                bool activado = valor == "Sí";
                pista.color = activado ? pistaActiva : pistaInactiva;
                indicador.anchoredPosition = new Vector2(activado ? 37f : 4f, -4f);
            }
            if (fondoModo && valor != null)
                fondoModo.color = valor.StartsWith("●") ? modoActivo : modoInactivo;
            etiqueta.fontSize = opciones.textoGrande ? Mathf.RoundToInt(tamano * 1.14f) : tamano;
            etiqueta.color = opciones.contraste ? (colorBase.grayscale > 0.45f ? Color.white : Color.black) : colorBase;
        }
    }
}
