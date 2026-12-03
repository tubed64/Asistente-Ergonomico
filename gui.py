"""Interfaz grafica del asistente ergonomico (Tkinter, sin instalar nada).

Permite iniciar el monitoreo, gestionar sesiones (CRUD) y ver resultados
sin usar la terminal. La logica sigue en los demas modulos: esta ventana
solo es la vista/controlador de escritorio.

Uso: doble clic en iniciar.bat, o  python gui.py
"""

import contextlib
import io
import os
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox, ttk

import reporte
from registro_db import MODOS, RegistroPostura

CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_DB = os.path.join(CARPETA, "registro_postura.db")
RUTA_LOG = os.path.join(CARPETA, "errores_gui.log")


def construir_argv(participante, modo, camara, notas="", db=RUTA_DB,
                   tolerancia_pct=20, depurar=False):
    """Valida los datos del formulario y arma los argumentos de main.py.

    Lanza ValueError con un mensaje legible si algo no es valido.
    """
    participante = (participante or "").strip()
    if not participante:
        raise ValueError("Escribe el nombre o clave del participante.")
    if modo.upper() not in MODOS:
        raise ValueError("Elige un modo valido.")
    try:
        camara = int(camara)
    except (TypeError, ValueError):
        raise ValueError("El numero de camara debe ser un entero.")
    if camara < 0:
        raise ValueError("El numero de camara no puede ser negativo.")
    try:
        tolerancia_pct = float(tolerancia_pct)
    except (TypeError, ValueError):
        raise ValueError("La tolerancia debe ser un numero (por ejemplo 12).")
    if not 5 <= tolerancia_pct <= 50:
        raise ValueError("La tolerancia debe estar entre 5 y 50 %.")
    argv = ["--participante", participante, "--modo", modo.lower(),
            "--camara", str(camara), "--notas", (notas or "").strip(),
            "--db", db, "--tolerancia", str(round(tolerancia_pct / 100, 4))]
    if depurar:
        argv.append("--depurar")
    return argv


def texto_reporte(db_ruta=RUTA_DB, participante=None):
    """Devuelve el mismo reporte de consola como texto para mostrarlo."""
    db = RegistroPostura(db_ruta)
    try:
        filas = reporte.recolectar(db, participante or None)
    finally:
        db.cerrar()
    if not filas:
        return "Todavia no hay sesiones registradas."
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        reporte.imprimir(filas, reporte.resumen_por_modo(filas))
    return salida.getvalue()


def registrar_error(texto):
    try:
        with open(RUTA_LOG, "a", encoding="utf-8") as f:
            f.write(texto + "\n")
    except OSError:
        pass


class Aplicacion(tk.Tk):
    def __init__(self, db_ruta=RUTA_DB):
        super().__init__()
        self.db_ruta = db_ruta
        self.title("Asistente Ergonomico")
        self.geometry("760x520")
        self.minsize(640, 420)
        cuaderno = ttk.Notebook(self)
        cuaderno.pack(fill="both", expand=True, padx=8, pady=8)
        self.tab_monitoreo = ttk.Frame(cuaderno, padding=16)
        self.tab_sesiones = ttk.Frame(cuaderno, padding=8)
        self.tab_resultados = ttk.Frame(cuaderno, padding=8)
        cuaderno.add(self.tab_monitoreo, text="Monitoreo")
        cuaderno.add(self.tab_sesiones, text="Sesiones")
        cuaderno.add(self.tab_resultados, text="Resultados")
        self._armar_monitoreo()
        self._armar_sesiones()
        self._armar_resultados()
        self.refrescar()

    # ---------- pestana Monitoreo ----------
    def _armar_monitoreo(self):
        f = self.tab_monitoreo
        self.var_participante = tk.StringVar()
        self.var_modo = tk.StringVar(value="intervencion")
        self.var_camara = tk.StringVar(value="0")
        ttk.Label(f, text="Participante").grid(row=0, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.var_participante, width=28).grid(
            row=0, column=1, sticky="w", pady=4)
        ttk.Label(f, text="Modo").grid(row=1, column=0, sticky="nw")
        marco = ttk.Frame(f)
        marco.grid(row=1, column=1, sticky="w", pady=4)
        ttk.Radiobutton(marco, text="Intervencion (con alertas)",
                        variable=self.var_modo,
                        value="intervencion").pack(anchor="w")
        ttk.Radiobutton(marco, text="Control (sin alertas)",
                        variable=self.var_modo, value="control").pack(
            anchor="w")
        ttk.Label(f, text="Camara").grid(row=2, column=0, sticky="w")
        ttk.Spinbox(f, from_=0, to=9, textvariable=self.var_camara,
                    width=5).grid(row=2, column=1, sticky="w", pady=4)
        ttk.Label(f, text="Notas").grid(row=3, column=0, sticky="w")
        self.var_notas = tk.StringVar()
        ttk.Entry(f, textvariable=self.var_notas, width=40).grid(
            row=3, column=1, sticky="w", pady=4)
        ttk.Label(f, text="Tolerancia (%)").grid(row=4, column=0,
                                                 sticky="w")
        self.var_tolerancia = tk.StringVar(value="12")
        ttk.Spinbox(f, from_=5, to=50, textvariable=self.var_tolerancia,
                    width=5).grid(row=4, column=1, sticky="w", pady=4)
        self.var_depurar = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Mostrar medidas en vivo (depuracion)",
                        variable=self.var_depurar).grid(
            row=5, column=1, sticky="w")
        ttk.Button(f, text="Iniciar monitoreo",
                   command=self.iniciar_monitoreo).grid(
            row=6, column=1, sticky="w", pady=14)
        ttk.Label(
            f, justify="left", foreground="#555555",
            text=("Al iniciar se abre la ventana de la camara.\n"
                  "Siéntate derecho y presiona C para calibrar.\n"
                  "Presiona Q para terminar y volver aqui.")).grid(
            row=7, column=0, columnspan=2, sticky="w")

    def iniciar_monitoreo(self):
        try:
            argv = construir_argv(
                self.var_participante.get(), self.var_modo.get(),
                self.var_camara.get(), self.var_notas.get(), self.db_ruta,
                self.var_tolerancia.get(), self.var_depurar.get())
        except ValueError as e:
            messagebox.showwarning("Faltan datos", str(e))
            return
        self.withdraw()  # oculta la ventana mientras corre el bucle OpenCV
        try:
            import main  # import tardio: abre mas rapido y facilita pruebas
            codigo = main.main(argv)
        except Exception:
            codigo = 2
            registrar_error(traceback.format_exc())
        finally:
            self.deiconify()
        if codigo == 1:
            messagebox.showerror(
                "Camara no disponible",
                "No se pudo abrir la camara. Cierra otras aplicaciones que "
                "la usen o prueba otro numero de camara.")
        elif codigo == 2:
            messagebox.showerror(
                "Error inesperado",
                f"El monitoreo termino con un error. Detalle en:\n{RUTA_LOG}")
        self.refrescar()

    # ---------- pestana Sesiones ----------
    def _armar_sesiones(self):
        f = self.tab_sesiones
        columnas = ("id", "participante", "modo", "inicio", "fin", "notas")
        self.arbol = ttk.Treeview(f, columns=columnas, show="headings",
                                  selectmode="browse", height=12)
        anchos = (40, 110, 120, 170, 170, 120)
        for c, a in zip(columnas, anchos):
            self.arbol.heading(c, text=c.capitalize())
            self.arbol.column(c, width=a, anchor="w")
        barra = ttk.Scrollbar(f, command=self.arbol.yview)
        self.arbol.configure(yscrollcommand=barra.set)
        self.arbol.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        f.rowconfigure(0, weight=1)
        f.columnconfigure(0, weight=1)
        botones = ttk.Frame(f)
        botones.grid(row=1, column=0, columnspan=2, sticky="w", pady=6)
        for texto, accion in (("Nueva", self.nueva_sesion),
                              ("Editar", self.editar_sesion),
                              ("Eliminar", self.eliminar_sesion),
                              ("Actualizar", self.refrescar)):
            ttk.Button(botones, text=texto, command=accion).pack(
                side="left", padx=(0, 6))

    def _id_seleccionado(self):
        sel = self.arbol.selection()
        if not sel:
            messagebox.showinfo("Sesiones", "Selecciona una sesion.")
            return None
        return int(self.arbol.item(sel[0], "values")[0])

    def _dialogo_sesion(self, titulo, inicial=None):
        """Formulario simple; devuelve dict o None si se cancela."""
        inicial = inicial or {}
        ventana = tk.Toplevel(self)
        ventana.title(titulo)
        ventana.transient(self)
        ventana.grab_set()
        v_part = tk.StringVar(value=inicial.get("participante", ""))
        v_modo = tk.StringVar(value=inicial.get("modo", "CONTROL"))
        v_notas = tk.StringVar(value=inicial.get("notas") or "")
        for i, (et, var) in enumerate((("Participante", v_part),
                                       ("Notas", v_notas))):
            fila = 0 if i == 0 else 2
            ttk.Label(ventana, text=et).grid(row=fila, column=0, padx=8,
                                             pady=6, sticky="w")
            ttk.Entry(ventana, textvariable=var, width=32).grid(
                row=fila, column=1, padx=8, pady=6)
        ttk.Label(ventana, text="Modo").grid(row=1, column=0, padx=8,
                                             sticky="w")
        ttk.Combobox(ventana, textvariable=v_modo, values=list(MODOS),
                     state="readonly", width=20).grid(
            row=1, column=1, padx=8, sticky="w")
        resultado = {}

        def aceptar():
            resultado.update(participante=v_part.get().strip(),
                             modo=v_modo.get(), notas=v_notas.get().strip())
            ventana.destroy()

        ttk.Button(ventana, text="Guardar", command=aceptar).grid(
            row=3, column=1, sticky="e", padx=8, pady=10)
        self.wait_window(ventana)
        return resultado or None

    def _con_db(self, accion):
        db = RegistroPostura(self.db_ruta)
        try:
            return accion(db)
        finally:
            db.cerrar()

    def nueva_sesion(self):
        datos = self._dialogo_sesion("Nueva sesion")
        if not datos:
            return
        try:
            self._con_db(lambda db: db.crear_sesion(
                datos["participante"], datos["modo"], datos["notas"]))
        except ValueError as e:
            messagebox.showwarning("Dato no valido", str(e))
        self.refrescar()

    def editar_sesion(self):
        id_sesion = self._id_seleccionado()
        if id_sesion is None:
            return
        actual = self._con_db(lambda db: db.obtener_sesion(id_sesion))
        datos = self._dialogo_sesion(f"Editar sesion {id_sesion}", actual)
        if not datos:
            return
        try:
            self._con_db(lambda db: db.actualizar_sesion(id_sesion, **datos))
        except ValueError as e:
            messagebox.showwarning("Dato no valido", str(e))
        self.refrescar()

    def eliminar_sesion(self):
        id_sesion = self._id_seleccionado()
        if id_sesion is None:
            return
        if messagebox.askyesno(
                "Eliminar",
                f"Se borrara la sesion {id_sesion} y todos sus eventos.\n"
                "Esta accion no se puede deshacer. ¿Continuar?"):
            self._con_db(lambda db: db.eliminar_sesion(id_sesion))
            self.refrescar()

    # ---------- pestana Resultados ----------
    def _armar_resultados(self):
        f = self.tab_resultados
        self.texto = tk.Text(f, wrap="none", font=("Consolas", 10),
                             height=18, state="disabled")
        self.texto.pack(fill="both", expand=True)
        botones = ttk.Frame(f)
        botones.pack(anchor="w", pady=6)
        ttk.Button(botones, text="Actualizar",
                   command=self.refrescar).pack(side="left", padx=(0, 6))
        ttk.Button(botones, text="Exportar CSV...",
                   command=self.exportar_csv).pack(side="left")

    def exportar_csv(self):
        ruta = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="metricas.csv",
            filetypes=[("CSV (Excel)", "*.csv")])
        if not ruta:
            return
        filas = self._con_db(reporte.recolectar)
        if not filas:
            messagebox.showinfo("Exportar", "No hay sesiones para exportar.")
            return
        reporte.exportar_csv(filas, ruta)
        messagebox.showinfo("Exportar", f"Archivo guardado en:\n{ruta}")

    # ---------- comun ----------
    def refrescar(self):
        self.arbol.delete(*self.arbol.get_children())
        for s in self._con_db(lambda db: db.listar_sesiones()):
            self.arbol.insert("", "end", values=(
                s["id_sesion"], s["participante"], s["modo"], s["inicio"],
                s["fin"] or "(abierta)", s["notas"] or ""))
        self.texto.configure(state="normal")
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", texto_reporte(self.db_ruta))
        self.texto.configure(state="disabled")


def main():
    try:
        Aplicacion().mainloop()
    except Exception:
        registrar_error(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
