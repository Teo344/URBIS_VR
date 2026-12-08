using UnityEngine;

namespace URBIS.HUD
{
    /// <summary>Paleta del HUD, la misma de los menús (verde pastel) más un naranja oscuro solo para alertas.</summary>
    public static class EstiloUrbis
    {
        public static readonly Color Texto = Hex(0x183629);
        public static readonly Color TextoSecundario = Hex(0x365B45);
        public static readonly Color Primario = Hex(0x006B3E);
        public static readonly Color PrimarioOscuro = Hex(0x075334);
        public static readonly Color Superficie = Hex(0xEFF4ED);
        public static readonly Color Fondo = Hex(0xE4EEE5);
        public static readonly Color Menta = Hex(0xC4E2CB);
        public static readonly Color MentaClara = Hex(0xDDF3D8);
        public static readonly Color Blanco = Color.white;
        public static readonly Color Alerta = Hex(0xA3410A);
        public static readonly Color AlertaFondo = Hex(0xFFE9D6);
        public static readonly Color Resalte = Hex(0x7DE3A6);
        public static readonly Color SubtituloFondo = new Color(0.094f, 0.212f, 0.161f, 0.92f);

        public static Color Hex(int rgb, float a = 1f)
            => new Color(((rgb >> 16) & 0xFF) / 255f, ((rgb >> 8) & 0xFF) / 255f, (rgb & 0xFF) / 255f, a);
    }
}
