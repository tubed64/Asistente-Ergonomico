"""Pruebas de la interfaz: logica del formulario y arranque de la ventana."""

import os
import tempfile
import unittest

try:
    import tkinter as tk
    import gui
except ImportError:  # equipo sin Tkinter
    gui = None


@unittest.skipIf(gui is None, "Tkinter no disponible")
class PruebasFormulario(unittest.TestCase):
    def test_argv_valido(self):
        argv = gui.construir_argv(" ana ", "CONTROL", "1", " luz baja ",
                                  "x.db")
        self.assertEqual(argv, ["--participante", "ana", "--modo", "control",
                                "--camara", "1", "--notas", "luz baja",
                                "--db", "x.db", "--tolerancia", "0.2"])

    def test_tolerancia_y_depuracion(self):
        argv = gui.construir_argv("ana", "control", "0", tolerancia_pct=12,
                                  depurar=True)
        self.assertIn("0.12", argv)
        self.assertEqual(argv[-1], "--depurar")

    def test_tolerancia_invalida(self):
        for mala in ("x", 2, 80):
            with self.assertRaises(ValueError):
                gui.construir_argv("ana", "control", "0",
                                   tolerancia_pct=mala)

    def test_participante_vacio(self):
        with self.assertRaises(ValueError):
            gui.construir_argv("  ", "control", "0")

    def test_modo_invalido(self):
        with self.assertRaises(ValueError):
            gui.construir_argv("ana", "otro", "0")

    def test_camara_invalida(self):
        for malo in ("a", "", "-1"):
            with self.assertRaises(ValueError):
                gui.construir_argv("ana", "control", malo)

    def test_reporte_sin_sesiones(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "v.db")
            self.assertIn("no hay sesiones", gui.texto_reporte(ruta).lower())


@unittest.skipIf(gui is None, "Tkinter no disponible")
class PruebasVentana(unittest.TestCase):
    def test_abre_y_lista_sesiones(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "v.db")
            try:
                app = gui.Aplicacion(ruta)
            except tk.TclError:
                self.skipTest("Sin pantalla disponible")
            try:
                app._con_db(lambda db: db.crear_sesion("ana", "CONTROL", ""))
                app.refrescar()
                filas = app.arbol.get_children()
                self.assertEqual(len(filas), 1)
                valores = app.arbol.item(filas[0], "values")
                self.assertEqual(valores[1], "ana")
            finally:
                app.destroy()


if __name__ == "__main__":
    unittest.main()
