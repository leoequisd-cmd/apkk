# -*- coding: utf-8 -*-
"""
CALCULADORA MATEMATICA Y DE INGENIERIA QUIMICA  (version Android / Kivy)

Misma logica que la version de escritorio (sympy), pero con interfaz Kivy.
Las graficas 2D y 3D se dibujan con Kivy (sin numpy ni matplotlib) para que
el APK compile sin problemas.
"""
import math
import os

import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application, convert_xor,
)

import kivy
from kivy.app import App
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import Color, Line, Quad, Rectangle
from kivy.metrics import dp, sp as kv_sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import NoTransition, Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.stencilview import StencilView
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton
from kivy.utils import get_color_from_hex as hexc
from kivy.utils import platform

# =========================================================
# COLORES Y FUENTES
# =========================================================
BG = hexc("#080D18")
PANEL = hexc("#111C2E")
PANEL2 = hexc("#192941")
BLUE = hexc("#38BDF8")
PURPLE = hexc("#A78BFA")
GREEN = hexc("#34D399")
WHITE = hexc("#F1F5F9")
MUTED = hexc("#94A3B8")

_mono = os.path.join(kivy.kivy_data_dir, "fonts", "RobotoMono-Regular.ttf")
MONO = _mono if os.path.exists(_mono) else "Roboto"

# =========================================================
# LOGICA MATEMATICA (sympy)
# =========================================================
x, y = sp.symbols("x y")

funciones = {
    "x": x, "y": y,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sqrt": sp.sqrt, "log": sp.log, "ln": sp.log,
    "exp": sp.exp, "abs": sp.Abs,
    "pi": sp.pi, "E": sp.E,
    "factorial": sp.factorial,
}

transformaciones = standard_transformations + (
    implicit_multiplication_application, convert_xor,
)


def interpretar(texto):
    if not texto.strip():
        raise ValueError("Escribe una expresión.")
    return parse_expr(texto, local_dict=funciones,
                      transformations=transformaciones)


def bonito(r):
    try:
        return sp.pretty(r, use_unicode=False, wrap_line=False)
    except Exception:
        return str(r)


def evaluar(f, *args):
    """Evalua f con floats; devuelve None si no es un real finito."""
    try:
        v = float(f(*args))
        return v if math.isfinite(v) else None
    except Exception:
        return None


def numero(texto):
    return float(sp.N(interpretar(texto)))


def rango(vals, robusto=True, margen=0.0):
    """Rango (min, max) de una lista; 'robusto' ignora valores extremos."""
    vals = sorted(vals)
    if not vals:
        return -1.0, 1.0
    if robusto and len(vals) > 20:
        lo = vals[int(0.01 * (len(vals) - 1))]
        hi = vals[int(0.99 * (len(vals) - 1))]
    else:
        lo, hi = vals[0], vals[-1]
    if hi - lo < 1e-12:
        return lo - 1.0, hi + 1.0
    span = hi - lo
    return lo - margen * span, hi + margen * span


def ticks(lo, hi, n=5):
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = 10 * mag
    for m in (1, 2, 5, 10):
        if raw <= m * mag:
            step = m * mag
            break
    v = math.ceil(lo / step) * step
    out = []
    while v <= hi + step * 1e-9 and len(out) < 20:
        out.append(v)
        v += step
    return out


def mapa_color(anclas):
    def f(t):
        t = min(max(t, 0.0), 1.0) * (len(anclas) - 1)
        i = min(int(t), len(anclas) - 2)
        u = t - i
        a, b = anclas[i], anclas[i + 1]
        return tuple(a[k] + (b[k] - a[k]) * u for k in range(3)) + (1,)
    return f


VIRIDIS = mapa_color([(0.267, 0.005, 0.329), (0.230, 0.322, 0.546),
                      (0.128, 0.567, 0.551), (0.370, 0.789, 0.383),
                      (0.993, 0.906, 0.144)])
PLASMA = mapa_color([(0.050, 0.030, 0.528), (0.494, 0.012, 0.658),
                     (0.798, 0.280, 0.470), (0.973, 0.585, 0.254),
                     (0.940, 0.975, 0.131)])

# =========================================================
# WIDGETS BASICOS
# =========================================================


class Titulo(Label):
    def __init__(self, texto, **kw):
        super().__init__(text=texto, color=BLUE, bold=True,
                         font_size=kv_sp(19), size_hint_y=None,
                         height=dp(44), **kw)


class Etiqueta(Label):
    """Texto alineado a la izquierda, con salto de linea y alto automatico."""

    def __init__(self, texto="", color=WHITE, tam=13, **kw):
        super().__init__(text=texto, color=color, font_size=kv_sp(tam),
                         size_hint_y=None, halign="left", valign="middle",
                         **kw)
        self.bind(width=lambda *_: setattr(self, "text_size",
                                           (self.width, None)))
        self.bind(texture_size=lambda *_: setattr(
            self, "height", max(dp(26), self.texture_size[1] + dp(8))))


class Rotulo(Label):
    """Etiqueta corta para filas (ancho fijo)."""

    def __init__(self, texto, ancho, **kw):
        super().__init__(text=texto, color=WHITE, font_size=kv_sp(13),
                         size_hint_x=None, width=dp(ancho), **kw)


class Entrada(TextInput):
    def __init__(self, texto="", **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(46))
        super().__init__(
            text=texto, multiline=False, write_tab=False,
            background_normal="", background_active="",
            background_color=PANEL, foreground_color=WHITE,
            cursor_color=BLUE, font_name=MONO, font_size=kv_sp(15),
            padding=[dp(10), dp(12), dp(10), dp(10)], **kw)


class Boton(Button):
    def __init__(self, texto, accion=None, color=PANEL2, alto=46, **kw):
        self._base = color
        self._acento = color == BLUE
        super().__init__(
            text=texto, background_normal="", background_down="",
            background_color=color, color=BG if self._acento else WHITE,
            bold=True, font_size=kv_sp(13), size_hint_y=None,
            height=dp(alto), **kw)
        self.bind(state=self._estado)
        if accion:
            self.bind(on_release=lambda *_: accion())

    def _estado(self, _, estado):
        if estado == "down":
            self.background_color = PURPLE if self._acento else BLUE
        else:
            self.background_color = self._base


class Resultado(ScrollView):
    """Caja de resultado con scroll horizontal y alto automatico."""

    def __init__(self, texto="Resultado", **kw):
        super().__init__(do_scroll_x=True, do_scroll_y=False,
                         size_hint_y=None, height=dp(56),
                         bar_width=dp(3), **kw)
        with self.canvas.before:
            Color(*PANEL)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._fondo, size=self._fondo)
        self.lbl = Label(text=texto, color=GREEN, font_name=MONO,
                         font_size=kv_sp(14), halign="left",
                         size_hint=(None, None))
        self.lbl.bind(texture_size=self._ajustar)
        self.add_widget(self.lbl)
        self._ajustar()

    def _fondo(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _ajustar(self, *_):
        w, h = self.lbl.texture_size
        self.lbl.size = (w + dp(24), h + dp(24))
        self.height = max(dp(56), h + dp(24))

    def poner(self, texto):
        self.lbl.text = texto


def fila(*widgets, alto=46):
    f = BoxLayout(orientation="horizontal", spacing=dp(8),
                  size_hint_y=None, height=dp(alto))
    for w in widgets:
        f.add_widget(w)
    return f


def selector(valores, defecto):
    return Spinner(text=defecto, values=valores, size_hint_y=None,
                   height=dp(46), background_normal="",
                   background_color=PANEL2, color=WHITE,
                   font_size=kv_sp(14))


def pantalla(nombre, titulo_txt):
    scr = Screen(name=nombre)
    sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
    caja = BoxLayout(orientation="vertical", spacing=dp(10),
                     padding=dp(12), size_hint_y=None)
    caja.bind(minimum_height=caja.setter("height"))
    sv.add_widget(caja)
    scr.add_widget(sv)
    caja.add_widget(Titulo(titulo_txt))
    return scr, caja


def mostrar_error(e):
    cont = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
    msg = Label(text=str(e)[:500], color=WHITE, halign="left",
                valign="middle", font_size=kv_sp(13))
    msg.bind(size=lambda w, _: setattr(w, "text_size", (w.width, None)))
    pop = Popup(title="CALCULADORA", content=cont, size_hint=(0.9, 0.4))
    cont.add_widget(msg)
    cont.add_widget(Boton("OK", pop.dismiss, BLUE))
    pop.open()


# Historial (global, se llena desde todas las pestañas)
historial = []
hist_box = BoxLayout(orientation="vertical", spacing=dp(4),
                     size_hint_y=None)
hist_box.bind(minimum_height=hist_box.setter("height"))


def guardar(texto):
    historial.append(texto)
    # index = len(children) -> queda arriba (lo mas reciente primero)
    hist_box.add_widget(Etiqueta(texto, tam=12),
                        index=len(hist_box.children))


# =========================================================
# GRAFICAS (dibujadas con Kivy)
# =========================================================


class Plot2D(StencilView):
    def __init__(self, **kw):
        super().__init__(size_hint_y=None, height=dp(320), **kw)
        self.series, self.titulo, self.xl, self.yl = [], "", "X", "Y"
        self.bind(pos=self.redibujar, size=self.redibujar)
        self.redibujar()

    def dibujar(self, series, titulo, xl="X", yl="Y"):
        self.series, self.titulo, self.xl, self.yl = series, titulo, xl, yl
        self.redibujar()

    def _txt(self, s, cx, cy, color=MUTED, ancla="c", tam=10):
        lb = CoreLabel(text=s, font_size=kv_sp(tam), color=color)
        lb.refresh()
        tex = lb.texture
        if tex is None:
            return
        w, h = tex.size
        px = cx - w / 2 if ancla == "c" else (cx - w if ancla == "r" else cx)
        Color(1, 1, 1, 1)
        Rectangle(texture=tex, pos=(px, cy - h / 2), size=(w, h))

    def redibujar(self, *_):
        self.canvas.clear()
        L, R, T, B = dp(62), dp(14), dp(30), dp(36)
        x0, y0 = self.x + L, self.y + B
        w, h = self.width - L - R, self.height - T - B
        with self.canvas:
            Color(*PANEL)
            Rectangle(pos=self.pos, size=self.size)
            if not self.series or w <= 10 or h <= 10:
                return
            xs = [p[0] for pts, _ in self.series for p in pts]
            ys = [p[1] for pts, _ in self.series for p in pts
                  if p[1] is not None]
            xa, xb = min(xs), max(xs)
            if xb <= xa:
                xb = xa + 1
            ya, yb = rango(ys, True, 0.06)
            span = yb - ya

            def fx(v):
                return x0 + (v - xa) / (xb - xa) * w

            def fy(v):
                return y0 + (v - ya) / span * h

            for t in ticks(xa, xb):
                Color(1, 1, 1, 0.12)
                Line(points=[fx(t), y0, fx(t), y0 + h], width=1)
                self._txt("%.4g" % t, fx(t), y0 - dp(10))
            for t in ticks(ya, yb):
                Color(1, 1, 1, 0.12)
                Line(points=[x0, fy(t), x0 + w, fy(t)], width=1)
                self._txt("%.4g" % t, x0 - dp(4), fy(t), ancla="r")
            Color(1, 1, 1, 0.65)
            if xa < 0 < xb:
                Line(points=[fx(0), y0, fx(0), y0 + h], width=1.2)
            if ya < 0 < yb:
                Line(points=[x0, fy(0), x0 + w, fy(0)], width=1.2)
            Color(*MUTED)
            Line(rectangle=(x0, y0, w, h), width=1)

            for pts, col in self.series:
                Color(*col)
                seg, prev = [], None
                for px, py in pts:
                    if py is None:
                        if len(seg) >= 4:
                            Line(points=seg, width=dp(1.5))
                        seg, prev = [], None
                        continue
                    if prev is not None and abs(py - prev) > span:
                        if len(seg) >= 4:
                            Line(points=seg, width=dp(1.5))
                        seg = []
                    lado = -1 if py < ya else (1 if py > yb else 0)
                    lado_prev = (0 if prev is None else
                                 (-1 if prev < ya else (1 if prev > yb else 0)))
                    if lado != 0 and lado == lado_prev:
                        # tramo fuera de la ventana: se omite
                        if len(seg) >= 4:
                            Line(points=seg, width=dp(1.5))
                        seg = []
                        prev = py
                        continue
                    seg += [fx(px), fy(min(max(py, ya), yb))]
                    prev = py
                if len(seg) >= 4:
                    Line(points=seg, width=dp(1.5))

            self._txt(self.titulo[:30], self.center_x, self.top - dp(14),
                      WHITE, tam=11)
            self._txt(self.xl, x0 + w / 2, self.y + dp(8), WHITE)
            self._txt(self.yl, self.x + dp(6), self.top - dp(14), WHITE,
                      ancla="l")


class Plot3D(StencilView):
    ZS = 0.8   # escala vertical

    def __init__(self, **kw):
        super().__init__(size_hint_y=None, height=dp(340), **kw)
        self.az, self.el = -50.0, 30.0
        self.datos = None
        self.bind(pos=self.redibujar, size=self.redibujar)
        self.redibujar()

    def dibujar(self, xs, ys, Z, titulo, etiquetas, cmap, robusto=True):
        zs = [v for fila_ in Z for v in fila_ if v is not None]
        if not zs:
            raise ValueError("No se pudo evaluar la funcion en el rango.")
        za, zb = rango(zs, robusto, 0.0)
        Zc = [[None if v is None else min(max(v, za), zb) for v in fila_]
              for fila_ in Z]
        self.datos = dict(xs=xs, ys=ys, Z=Zc, za=za, zb=zb, titulo=titulo,
                          et=etiquetas, cmap=cmap)
        self.redibujar()

    def _txt(self, s, cx, cy, color=MUTED, tam=10):
        lb = CoreLabel(text=s, font_size=kv_sp(tam), color=color)
        lb.refresh()
        tex = lb.texture
        if tex is None:
            return
        Color(1, 1, 1, 1)
        Rectangle(texture=tex, size=tex.size,
                  pos=(cx - tex.width / 2, cy - tex.height / 2))

    def redibujar(self, *_):
        self.canvas.clear()
        with self.canvas:
            Color(*PANEL)
            Rectangle(pos=self.pos, size=self.size)
            d = self.datos
            if not d:
                return
            xs, ys, Z, za, zb = d["xs"], d["ys"], d["Z"], d["za"], d["zb"]
            xa, xb, ya, yb = xs[0], xs[-1], ys[0], ys[-1]
            ca, sa = math.cos(math.radians(self.az)), math.sin(
                math.radians(self.az))
            ce, se = math.cos(math.radians(self.el)), math.sin(
                math.radians(self.el))
            ZS = self.ZS

            def proy(nx, ny, nz):
                xr = nx * ca - ny * sa
                yr = nx * sa + ny * ca
                return xr, nz * ce + yr * se, yr * ce - nz * se

            esquinas = [proy(a, b, c) for a in (-1, 1) for b in (-1, 1)
                        for c in (-ZS, ZS)]
            minx = min(p[0] for p in esquinas)
            maxx = max(p[0] for p in esquinas)
            miny = min(p[1] for p in esquinas)
            maxy = max(p[1] for p in esquinas)
            aw = self.width - dp(40)
            ah = self.height - dp(70)
            if aw <= 10 or ah <= 10:
                return
            s = min(aw / (maxx - minx), ah / (maxy - miny))
            cx = self.x + self.width / 2
            cy = self.y + dp(30) + ah / 2

            def pix(p):
                return (cx + (p[0] - (minx + maxx) / 2) * s,
                        cy + (p[1] - (miny + maxy) / 2) * s)

            # caja base y ejes
            base = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                base += list(pix(proy(a, b, -ZS)))
            Color(1, 1, 1, 0.25)
            Line(points=base, close=True, width=1)
            ejes = [((1, -1, -ZS), BLUE, d["et"][0]),
                    ((-1, 1, -ZS), PURPLE, d["et"][1]),
                    ((-1, -1, ZS), GREEN, d["et"][2])]
            o = pix(proy(-1, -1, -ZS))
            for fin, col, _et in ejes:
                e_ = pix(proy(*fin))
                Color(*col)
                Line(points=[o[0], o[1], e_[0], e_[1]], width=1.6)

            # superficie (algoritmo del pintor: de lo lejano a lo cercano)
            quads = []
            for i in range(len(xs) - 1):
                for j in range(len(ys) - 1):
                    esq = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                    if any(Z[a][b] is None for a, b in esq):
                        continue
                    pts, dep, zm = [], 0.0, 0.0
                    for a, b in esq:
                        nx = 2 * (xs[a] - xa) / (xb - xa) - 1
                        ny = 2 * (ys[b] - ya) / (yb - ya) - 1
                        nz = ZS * (2 * (Z[a][b] - za) / (zb - za) - 1)
                        p = proy(nx, ny, nz)
                        pts += list(pix(p))
                        dep += p[2]
                        zm += Z[a][b]
                    quads.append((dep / 4, zm / 4, pts))
            quads.sort(key=lambda q: -q[0])
            for _dep, zm, pts in quads:
                Color(*d["cmap"]((zm - za) / (zb - za)))
                Quad(points=pts)
                Color(0, 0, 0, 0.18)
                Line(points=pts, close=True, width=1)

            for fin, col, et in ejes:
                e_ = pix(proy(*fin))
                self._txt(et, e_[0], e_[1] + dp(8), col, tam=11)
            self._txt(d["titulo"][:34], self.center_x, self.top - dp(14),
                      WHITE, tam=11)
            self._txt("Z: %.4g .. %.4g" % (za, zb), self.center_x,
                      self.y + dp(12))


# =========================================================
# PESTAÑAS
# =========================================================
def tab_calculadora(nombre):
    scr, caja = pantalla(nombre, "CALCULADORA CIENTIFICA")
    e = Entrada()
    res = Resultado()
    caja.add_widget(e)
    caja.add_widget(res)

    def calcular(*_):
        try:
            r = sp.simplify(interpretar(e.text))
            txt = "Resultado:\n" + bonito(r)
            if getattr(r, "is_number", False) and not (
                    r.is_Integer or r.is_Float):
                txt += "\n\n~ " + str(sp.N(r, 12))
            res.poner(txt)
            guardar("%s = %s" % (e.text, r))
        except Exception as exc:
            mostrar_error(exc)

    def limpiar():
        e.text = ""
        res.poner("Resultado")

    teclas = [
        ["7", "8", "9", "/", "sqrt("],
        ["4", "5", "6", "*", "sin("],
        ["1", "2", "3", "-", "cos("],
        ["0", ".", "^", "+", "tan("],
        ["(", ")", "pi", "log(", "ln("],
        ["exp(", "abs(", "E", "x", "DEL"],
    ]
    grid = GridLayout(cols=5, spacing=dp(6), size_hint_y=None,
                      row_default_height=dp(50), row_force_default=True)
    grid.bind(minimum_height=grid.setter("height"))
    for filas in teclas:
        for t in filas:
            if t == "DEL":
                accion = e.do_backspace
            else:
                accion = (lambda t=t: e.insert_text(t))
            grid.add_widget(Boton(t, accion, alto=50))
    caja.add_widget(grid)

    b_ac = Boton("AC", limpiar, alto=50, size_hint_x=0.3)
    b_calc = Boton("CALCULAR", calcular, BLUE, alto=50, size_hint_x=0.7)
    caja.add_widget(fila(b_ac, b_calc, alto=50))
    e.bind(on_text_validate=calcular)
    return scr


def tab_derivadas(nombre):
    scr, caja = pantalla(nombre, "CALCULO DIFERENCIAL")
    e = Entrada("x^3 + 2*x^2 - 5*x")
    orden = selector([str(i) for i in range(1, 11)], "1")
    res = Resultado()

    def derivar(*_):
        try:
            expr = interpretar(e.text)
            n = int(orden.text)
            r = sp.simplify(sp.diff(expr, x, n))
            res.poner("Derivada de orden %d:\n%s" % (n, bonito(r)))
            guardar("Derivada orden %d: %s" % (n, r))
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(e)
    caja.add_widget(fila(Rotulo("Orden:", 70), orden))
    caja.add_widget(Boton("CALCULAR DERIVADA", derivar, BLUE))
    caja.add_widget(res)
    e.bind(on_text_validate=derivar)
    return scr


def tab_algebra(nombre):
    scr, caja = pantalla(nombre, "HERRAMIENTAS ALGEBRAICAS")
    e = Entrada("x^2 + 5*x + 6")
    res = Resultado()

    def algebra(tipo):
        try:
            texto = e.text
            if tipo == "resolver":
                if "=" in texto:
                    izq, der = texto.split("=", 1)
                    expr = interpretar(izq) - interpretar(der)
                else:
                    expr = interpretar(texto)
                r = sp.solve(expr, x)
            else:
                expr = interpretar(texto)
                if tipo == "simplificar":
                    r = sp.simplify(expr)
                elif tipo == "factorizar":
                    r = sp.factor(expr)
                else:
                    r = sp.expand(expr)
            res.poner("Resultado:\n" + bonito(r))
            guardar("Algebra %s: %s" % (tipo, r))
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(e)
    grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None,
                      row_default_height=dp(46), row_force_default=True)
    grid.bind(minimum_height=grid.setter("height"))
    for texto, tipo in [("SIMPLIFICAR", "simplificar"),
                        ("FACTORIZAR", "factorizar"),
                        ("DESARROLLAR", "desarrollar"),
                        ("RESOLVER", "resolver")]:
        grid.add_widget(Boton(texto, (lambda t=tipo: algebra(t))))
    caja.add_widget(grid)
    caja.add_widget(res)
    return scr


def tab_2d(nombre):
    scr, caja = pantalla(nombre, "GRAFICADOR DE FUNCIONES 2D")
    e = Entrada("x^2")
    e_min, e_max = Entrada("-10"), Entrada("10")
    plot = Plot2D()

    def graficar(*_):
        try:
            expr = interpretar(e.text)
            if expr.free_symbols - {x}:
                raise ValueError("Solo puedes usar la variable x.")
            a, b = numero(e_min.text), numero(e_max.text)
            if a >= b:
                raise ValueError("El valor Desde debe ser menor que Hasta.")
            f = sp.lambdify(x, expr, modules=["math"])
            n = 700
            pts = []
            for k in range(n):
                xv = a + (b - a) * k / (n - 1)
                pts.append((xv, evaluar(f, xv)))
            if all(p[1] is None for p in pts):
                raise ValueError("No se pudo evaluar la funcion en ese rango.")
            plot.dibujar([(pts, BLUE)], "f(x) = " + sp.sstr(expr), "X", "Y")
            guardar("Grafica 2D: %s" % expr)
        except Exception as exc:
            mostrar_error(exc)

    def gases(*_):
        try:
            n, R, V = 1.0, 8.314, 0.01
            pts = []
            for k in range(200):
                T = 250 + 350 * k / 199
                pts.append((T, n * R * T / V))
            plot.dibujar([(pts, GREEN)], "Gases ideales: P vs T",
                         "Temperatura (K)", "Presion (Pa)")
            guardar("Grafica de presion contra temperatura")
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(e)
    caja.add_widget(fila(Rotulo("Desde:", 60), e_min,
                         Rotulo("Hasta:", 60), e_max))
    caja.add_widget(fila(Boton("GRAFICAR FUNCION", graficar, BLUE),
                         Boton("GASES: P vs T", gases)))
    caja.add_widget(plot)
    e.bind(on_text_validate=graficar)
    return scr


def tab_3d(nombre):
    scr, caja = pantalla(nombre, "MODELOS Y SUPERFICIES 3D")
    e = Entrada("x^2 + y^2")
    plot = Plot3D()
    N = 27

    def graficar(*_):
        try:
            expr = interpretar(e.text)
            if expr.free_symbols - {x, y}:
                raise ValueError("Solo puedes usar las variables x e y.")
            f = sp.lambdify((x, y), expr, modules=["math"])
            vals = [-5 + 10 * k / (N - 1) for k in range(N)]
            Z = [[evaluar(f, a, b) for b in vals] for a in vals]
            plot.dibujar(vals, vals, Z, "z = " + sp.sstr(expr),
                         ("X", "Y", "Z"), VIRIDIS)
            guardar("Grafica 3D: %s" % expr)
        except Exception as exc:
            mostrar_error(exc)

    def gases(*_):
        try:
            n, R = 1.0, 8.314
            T = [250 + 350 * k / (N - 1) for k in range(N)]
            V = [0.01 + 0.09 * k / (N - 1) for k in range(N)]
            Z = [[n * R * t / v for v in V] for t in T]
            plot.dibujar(T, V, Z, "Ley de gases ideales",
                         ("T (K)", "V (m3)", "P (Pa)"), PLASMA,
                         robusto=False)
            guardar("Modelo 3D de gases ideales")
        except Exception as exc:
            mostrar_error(exc)

    def cambiar(attr):
        def _f(_, valor):
            setattr(plot, attr, valor)
            plot.redibujar()
        return _f

    s_az = Slider(min=-180, max=180, value=plot.az, size_hint_y=None,
                  height=dp(36))
    s_el = Slider(min=5, max=85, value=plot.el, size_hint_y=None,
                  height=dp(36))
    s_az.bind(value=cambiar("az"))
    s_el.bind(value=cambiar("el"))

    caja.add_widget(e)
    caja.add_widget(fila(Boton("GRAFICAR SUPERFICIE", graficar, BLUE),
                         Boton("MODELO 3D DE GASES", gases)))
    caja.add_widget(plot)
    caja.add_widget(Etiqueta("Rotar (azimut)", MUTED, 12))
    caja.add_widget(s_az)
    caja.add_widget(Etiqueta("Inclinar (elevacion)", MUTED, 12))
    caja.add_widget(s_el)
    e.bind(on_text_validate=graficar)
    return scr


def tab_integrales(nombre):
    scr, caja = pantalla(nombre, "CALCULO INTEGRAL")
    e = Entrada("x^2")
    tipo = selector(["Indefinida", "Definida"], "Indefinida")
    e_a, e_b = Entrada("0"), Entrada("1")
    res = Resultado()

    def integrar(*_):
        try:
            expr = interpretar(e.text)
            if tipo.text == "Indefinida":
                r = sp.integrate(expr, x)
            else:
                r = sp.integrate(expr, (x, interpretar(e_a.text),
                                        interpretar(e_b.text)))
            res.poner("Resultado:\n" + bonito(r))
            guardar("Integral: %s" % r)
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(e)
    caja.add_widget(tipo)
    caja.add_widget(fila(Rotulo("Inferior:", 70), e_a,
                         Rotulo("Superior:", 70), e_b))
    caja.add_widget(Boton("CALCULAR INTEGRAL", integrar, BLUE))
    caja.add_widget(res)
    e.bind(on_text_validate=integrar)
    return scr


def tab_limites(nombre):
    scr, caja = pantalla(nombre, "CALCULO DE LIMITES")
    e = Entrada("sin(x)/x")
    e_punto = Entrada("0")
    direccion = selector(["Ambos lados", "Por la derecha",
                          "Por la izquierda"], "Ambos lados")
    res = Resultado()

    def calcular(*_):
        try:
            expr = interpretar(e.text)
            punto = interpretar(e_punto.text)
            d = {"Ambos lados": "+-", "Por la derecha": "+",
                 "Por la izquierda": "-"}[direccion.text]
            r = sp.limit(expr, x, punto, dir=d)
            res.poner("Limite:\n" + bonito(r))
            guardar("Limite: %s" % r)
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(e)
    caja.add_widget(fila(Rotulo("x tiende a:", 90), e_punto))
    caja.add_widget(direccion)
    caja.add_widget(Boton("CALCULAR LIMITE", calcular, BLUE))
    caja.add_widget(res)
    e.bind(on_text_validate=calcular)
    return scr


def tab_quimica(nombre):
    scr, caja = pantalla(nombre, "INGENIERIA QUIMICA")

    def seccion(texto):
        caja.add_widget(Etiqueta(texto, BLUE, 14, bold=True))

    def campo(etiqueta, valor):
        caja.add_widget(Etiqueta(etiqueta, WHITE, 12))
        ent = Entrada(valor)
        caja.add_widget(ent)
        return ent

    def positivo(*valores):
        if any(v <= 0 for v in valores):
            raise ValueError("Los valores deben ser mayores que cero.")

    # 1. Gases ideales
    seccion("1. LEY DE LOS GASES IDEALES")
    e_n = campo("Cantidad de sustancia (mol):", "1")
    e_t = campo("Temperatura (K):", "300")
    e_v = campo("Volumen (m3):", "0.025")
    r_gas = Resultado("Presion: -- Pa")

    def gases(*_):
        try:
            n, T, V = float(e_n.text), float(e_t.text), float(e_v.text)
            positivo(n, T, V)
            P = n * 8.314462618 * T / V
            r_gas.poner("Presion: {:,.4f} Pa\n         {:.5f} atm".format(
                P, P / 101325))
            guardar("Gases ideales: P = %s Pa" % P)
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(Boton("CALCULAR PRESION", gases))
    caja.add_widget(r_gas)

    # 2. Densidad
    seccion("2. DENSIDAD")
    e_m = campo("Masa (kg):", "10")
    e_vd = campo("Volumen (m3):", "2")
    r_dens = Resultado("Densidad: -- kg/m3")

    def densidad(*_):
        try:
            m, v = float(e_m.text), float(e_vd.text)
            if m < 0 or v <= 0:
                raise ValueError("La masa no puede ser negativa y el "
                                 "volumen debe ser positivo.")
            d = m / v
            r_dens.poner("Densidad: {:,.5f} kg/m3".format(d))
            guardar("Densidad: %s kg/m3" % d)
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(Boton("CALCULAR DENSIDAD", densidad))
    caja.add_widget(r_dens)

    # 3. Flujo masico
    seccion("3. FLUJO MASICO")
    e_df = campo("Densidad (kg/m3):", "1000")
    e_q = campo("Caudal volumetrico (m3/s):", "0.01")
    r_flujo = Resultado("Flujo masico: -- kg/s")

    def flujo(*_):
        try:
            d, q = float(e_df.text), float(e_q.text)
            if d < 0 or q < 0:
                raise ValueError("Los valores no pueden ser negativos.")
            m = d * q
            r_flujo.poner("Flujo masico: {:,.5f} kg/s".format(m))
            guardar("Flujo masico: %s kg/s" % m)
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(Boton("CALCULAR FLUJO MASICO", flujo))
    caja.add_widget(r_flujo)

    # 4. Calor transferido
    seccion("4. CALOR TRANSFERIDO")
    e_mq = campo("Masa (kg):", "2")
    e_cp = campo("Calor especifico (J/kg K):", "4184")
    e_dt = campo("Cambio de temperatura (K):", "20")
    r_calor = Resultado("Calor: -- J")

    def calor(*_):
        try:
            m, cp, dt = float(e_mq.text), float(e_cp.text), float(e_dt.text)
            if m < 0 or cp < 0:
                raise ValueError("La masa y el calor especifico no pueden "
                                 "ser negativos.")
            Q = m * cp * dt
            r_calor.poner("Calor transferido: {:,.4f} J\n"
                          "                  {:,.4f} kJ".format(Q, Q / 1000))
            guardar("Calor transferido: %s J" % Q)
        except Exception as exc:
            mostrar_error(exc)

    caja.add_widget(Boton("CALCULAR CALOR", calor))
    caja.add_widget(r_calor)
    return scr


def tab_historial(nombre):
    scr, caja = pantalla(nombre, "HISTORIAL DE OPERACIONES")

    def borrar():
        historial.clear()
        hist_box.clear_widgets()

    caja.add_widget(Boton("BORRAR HISTORIAL", borrar))
    caja.add_widget(hist_box)
    return scr


# =========================================================
# APP
# =========================================================
class CalculadoraApp(App):
    title = "CALCULADORA"

    def build(self):
        Window.clearcolor = BG
        if platform != "android":
            Window.size = (400, 780)
        else:
            Window.softinput_mode = "below_target"

        raiz = BoxLayout(orientation="vertical")
        raiz.add_widget(Label(text="CALCULADORA", color=BLUE, bold=True,
                              font_size=kv_sp(24), size_hint_y=None,
                              height=dp(40)))
        raiz.add_widget(Label(
            text="SISTEMA MATEMATICO Y DE INGENIERIA QUIMICA",
            color=PURPLE, bold=True, font_size=kv_sp(10),
            size_hint_y=None, height=dp(18)))

        barra = ScrollView(do_scroll_y=False, size_hint_y=None,
                           height=dp(46), bar_width=0)
        fila_tabs = BoxLayout(orientation="horizontal", size_hint_x=None,
                              spacing=dp(4), padding=[dp(6), dp(4)])
        fila_tabs.bind(minimum_width=fila_tabs.setter("width"))
        barra.add_widget(fila_tabs)
        raiz.add_widget(barra)

        sm = ScreenManager(transition=NoTransition())
        raiz.add_widget(sm)

        pestanas = [
            ("Calculadora", tab_calculadora), ("Derivadas", tab_derivadas),
            ("Algebra", tab_algebra), ("Graficas 2D", tab_2d),
            ("Graficas 3D", tab_3d), ("Integrales", tab_integrales),
            ("Limites", tab_limites), ("Ing. Quimica", tab_quimica),
            ("Historial", tab_historial),
        ]

        def estilo(btn, estado):
            activo = estado == "down"
            btn.background_color = PANEL2 if activo else PANEL
            btn.color = BLUE if activo else WHITE

        for i, (nombre, constructor) in enumerate(pestanas):
            sm.add_widget(constructor(nombre))
            tb = ToggleButton(
                text=nombre, group="tabs", allow_no_selection=False,
                size_hint=(None, 1), width=dp(112), bold=True,
                font_size=kv_sp(12), background_normal="",
                background_down="")
            tb.bind(state=estilo)
            tb.bind(on_press=lambda b, n=nombre: setattr(sm, "current", n))
            fila_tabs.add_widget(tb)
            if i == 0:
                tb.state = "down"
            estilo(tb, tb.state)
        sm.current = pestanas[0][0]
        return raiz


if __name__ == "__main__":
    CalculadoraApp().run()
