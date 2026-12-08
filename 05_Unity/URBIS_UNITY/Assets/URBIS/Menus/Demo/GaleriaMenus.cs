using UnityEngine;
using UnityEngine.UI;

namespace URBIS.Menus.Demo
{
    public class GaleriaMenus : MonoBehaviour
    {
        [SerializeField] MenuUrbis menus;
        [SerializeField] Text aviso;
        void Start()
        {
            menus.alIniciar.AddListener(modo => aviso.text = "Inicio solicitado · " + modo);
            menus.alPracticar.AddListener(() => aviso.text = "Práctica de controles solicitada");
            menus.alReanudar.AddListener(() => aviso.text = "Reanudación solicitada");
            foreach (Button boton in GetComponentsInChildren<Button>())
            {
                if (boton.name == "VerInicio") boton.onClick.AddListener(menus.MostrarInicio);
                if (boton.name == "VerPausa") boton.onClick.AddListener(menus.MostrarPausa);
                if (boton.name == "VerResultados") boton.onClick.AddListener(menus.MostrarResultados);
            }
        }
    }
}
