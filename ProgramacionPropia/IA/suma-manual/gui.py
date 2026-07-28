#!/usr/bin/env python3
"""
GUI con PySide6: red neuronal que aprende a sumar.
Arquitectura: 2 → 4 (ReLU) → 1
"""

import sys
import numpy as np
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QGroupBox, QGridLayout,
    QSplitter, QFrame, QSizePolicy,
)
from PySide6.QtCore import Qt, QThread, Signal, QObject, QPointF
from PySide6.QtGui  import (
    QPainter, QPen, QBrush, QColor, QFont, QPainterPath,
)
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QValueAxis

# ── Paleta ─────────────────────────────────────────────────────────────────────

C = {
    "bg":     "#1e1e2e",
    "bg2":    "#2a2a3e",
    "border": "#3a3a5e",
    "accent": "#7c3aed",
    "green":  "#22c55e",
    "red":    "#ef4444",
    "text":   "#e2e8f0",
    "muted":  "#94a3b8",
}

STYLE = f"""
QMainWindow, QWidget {{
    background-color: {C['bg']};
    color: {C['text']};
    font-size: 10pt;
}}
QLineEdit {{
    background-color: {C['bg2']};
    border: 1px solid {C['border']};
    border-radius: 4px;
    padding: 3px 6px;
    color: {C['text']};
    font-family: monospace;
}}
QLineEdit:focus {{ border: 1px solid {C['accent']}; }}
QPushButton {{
    border-radius: 4px;
    padding: 6px 14px;
    font-weight: bold;
    color: white;
}}
QPushButton:disabled {{ background-color: {C['border']}; color: {C['muted']}; }}
QGroupBox {{
    background-color: {C['bg2']};
    border: 1px solid {C['border']};
    border-radius: 6px;
    margin-top: 10px;
    padding: 6px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top center;
    color: {C['muted']};
    font-size: 8pt;
    padding: 0 4px;
}}
QSplitter::handle {{ background-color: {C['border']}; }}
QLabel {{ background: transparent; }}
"""


# ── Modelo ─────────────────────────────────────────────────────────────────────

class Red:
    def __init__(self):
        self.W1 = np.random.randn(2, 4) * np.sqrt(2 / 2)
        self.b1 = np.zeros(4)
        self.W2 = np.random.randn(4, 1) * np.sqrt(2 / 4)
        self.b2 = np.zeros(1)
        self._z1 = self._a1 = None

    def _relu(self, x):      return np.maximum(0, x)
    def _relu_grad(self, x): return (x > 0).astype(float)

    def predecir(self, x):
        self._z1 = x @ self.W1 + self.b1
        self._a1 = self._relu(self._z1)
        return self._a1 @ self.W2 + self.b2

    def _retropropagar(self, x, yp, yt, lr):
        n   = x.shape[0]
        dz2 = 2 * (yp - yt) / n
        dW2 = self._a1.T @ dz2;       db2 = dz2.sum(0)
        da1 = dz2 @ self.W2.T
        dz1 = da1 * self._relu_grad(self._z1)
        dW1 = x.T @ dz1;              db1 = dz1.sum(0)
        self.W1 -= lr*dW1; self.b1 -= lr*db1
        self.W2 -= lr*dW2; self.b2 -= lr*db2

    def entrenar_epoca(self, pares, lr=0.001, batch_size=32):
        np.random.shuffle(pares)
        total, n = 0.0, 0
        for i in range(0, len(pares), batch_size):
            b = pares[i:i+batch_size]
            x, y = b[:, :2], b[:, 2:3]
            yp = self.predecir(x)
            total += np.mean((yp - y) ** 2)
            self._retropropagar(x, yp, y, lr)
            n += 1
        return total / n


def generar_datos(n=5000):
    a = np.random.uniform(0, 10, n)
    b = np.random.uniform(0, 10, n)
    return np.stack([a, b, a + b], axis=1)


# ── Worker de entrenamiento ────────────────────────────────────────────────────

class Worker(QObject):
    epoch_done = Signal(int, int, float)   # época actual, total, pérdida
    finished   = Signal()

    def __init__(self, red, datos, epocas, lr):
        super().__init__()
        self.red    = red
        self.datos  = datos
        self.epocas = epocas
        self.lr     = lr
        self._stop  = False

    def stop(self):
        self._stop = True

    def run(self):
        for e in range(1, self.epocas + 1):
            if self._stop:
                break
            perdida = self.red.entrenar_epoca(self.datos, lr=self.lr)
            self.epoch_done.emit(e, self.epocas, perdida)
        self.finished.emit()


# ── Canvas de visualización de la red ─────────────────────────────────────────

class NetworkCanvas(QWidget):
    def __init__(self, red: Red):
        super().__init__()
        self.red          = red
        self.activaciones = None
        self.setMinimumSize(300, 240)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_activaciones(self, activaciones):
        self.activaciones = activaciones
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        W, H = self.width(), self.height()
        R    = min(W, H) // 14          # radio de neurona

        n_por_capa  = [2, 4, 1]
        xs          = [int(W * 0.15), int(W * 0.50), int(W * 0.85)]
        etiquetas   = [["a", "b"], ["n₀","n₁","n₂","n₃"], ["Σ"]]
        nombres_cap = ["Entrada", "Oculta (ReLU)", "Salida"]

        def y(capa, idx):
            n    = n_por_capa[capa]
            paso = H / (n + 1)
            return int(paso * (idx + 1))

        def peso_pen(w):
            mag = min(abs(w) / 2.5, 1.0)
            v   = int(mag * 220)
            color = QColor(0, v, 0) if w >= 0 else QColor(v, 0, 0)
            pen = QPen(color, max(0.5, min(abs(w) * 1.8, 5.0)))
            return pen

        # Conexiones W1
        for i in range(2):
            for j in range(4):
                p.setPen(peso_pen(self.red.W1[i, j]))
                p.drawLine(xs[0], y(0, i), xs[1], y(1, j))

        # Conexiones W2
        for i in range(4):
            p.setPen(peso_pen(self.red.W2[i, 0]))
            p.drawLine(xs[1], y(1, i), xs[2], y(2, 0))

        # Neuronas
        font_lbl  = QFont("Helvetica", max(7, R // 2), QFont.Bold)
        font_act  = QFont("Courier",   max(6, R // 2 - 1))
        font_cap  = QFont("Helvetica", 7)
        p.setFont(font_lbl)

        for capa in range(3):
            for idx in range(n_por_capa[capa]):
                cx, cy = xs[capa], y(capa, idx)

                # Relleno según activación
                fill = QColor(C["bg2"])
                act_val = None
                if self.activaciones and self.activaciones[capa] is not None:
                    a = self.activaciones[capa][idx]
                    act_val = a
                    mag = min(abs(a) / 12, 1.0)
                    v   = int(mag * 180)
                    fill = QColor(v // 3, v, v // 3)

                p.setPen(QPen(QColor(C["accent"]), 2))
                p.setBrush(QBrush(fill))
                p.drawEllipse(cx - R, cy - R, R * 2, R * 2)

                p.setPen(QColor(C["text"]))
                p.setFont(font_lbl)
                p.drawText(cx - R, cy - R, R * 2, R * 2,
                           Qt.AlignCenter, etiquetas[capa][idx])

                if act_val is not None:
                    p.setFont(font_act)
                    p.setPen(QColor(C["green"]))
                    p.drawText(cx - R, cy + R + 2, R * 2, 14,
                               Qt.AlignCenter, f"{act_val:.2f}")

        # Nombres de capa
        p.setFont(font_cap)
        p.setPen(QColor(C["muted"]))
        for capa, x in enumerate(xs):
            p.drawText(x - 40, H - 14, 80, 14,
                       Qt.AlignCenter, nombres_cap[capa])

        # Leyenda
        p.drawText(0, H - 2, W, 12, Qt.AlignCenter,
                   "verde = peso positivo  /  rojo = negativo  /  grosor = magnitud")


# ── Ventana principal ──────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Red neuronal — Aprendiendo a sumar")
        self.setMinimumSize(940, 660)

        self.red      = Red()
        self.datos    = None
        self.perdidas = []
        self.thread   = None
        self.worker   = None
        self._entries = {}          # (key, r, c) → QLineEdit

        self._setup_ui()
        self._refrescar_tabla()

    # ── Construcción de la UI ──────────────────────────────────────────────────

    def _setup_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        vbox = QVBoxLayout(root)
        vbox.setSpacing(6)
        vbox.setContentsMargins(10, 10, 10, 10)

        # ── fila 0: canvas red + gráfica ──
        splitter = QSplitter(Qt.Horizontal)
        self.canvas = NetworkCanvas(self.red)
        splitter.addWidget(self.canvas)
        splitter.addWidget(self._make_chart())
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        vbox.addWidget(splitter, stretch=3)

        # ── fila 1: controles ──
        vbox.addWidget(self._make_controls(), stretch=0)

        # ── fila 2: tabla de pesos ──
        vbox.addWidget(self._make_weight_table(), stretch=2)

        # ── fila 3: prueba ──
        vbox.addWidget(self._make_test_panel(), stretch=0)

    # ── Panel de controles ─────────────────────────────────────────────────────

    def _make_controls(self):
        frame = QFrame()
        frame.setStyleSheet(f"background-color: {C['bg2']}; border-radius: 6px;")
        row = QHBoxLayout(frame)
        row.setContentsMargins(12, 8, 12, 8)

        def lbl(txt):
            l = QLabel(txt)
            l.setStyleSheet(f"color: {C['text']};")
            return l

        def campo(val, ancho=70):
            e = QLineEdit(val)
            e.setFixedWidth(ancho)
            return e

        def sep():
            f = QFrame()
            f.setFrameShape(QFrame.VLine)
            f.setStyleSheet(f"color: {C['border']};")
            return f

        row.addWidget(lbl("Ejemplos:"))
        self.inp_n = campo("5000", 60)
        row.addWidget(self.inp_n)
        self.btn_datos = QPushButton("Generar datos")
        self.btn_datos.setStyleSheet(
            f"background-color: {C['bg2']}; border: 1px solid {C['border']}; color: {C['text']};")
        self.btn_datos.clicked.connect(self._generar_datos)
        row.addWidget(self.btn_datos)

        row.addWidget(sep())

        row.addWidget(lbl("Épocas:"))
        self.inp_epocas = campo("50", 55)
        row.addWidget(self.inp_epocas)
        row.addWidget(lbl("LR:"))
        self.inp_lr = campo("0.001", 65)
        row.addWidget(self.inp_lr)

        self.btn_train = QPushButton("▶  Entrenar")
        self.btn_train.setStyleSheet(f"background-color: {C['green']};")
        self.btn_train.clicked.connect(self._entrenar)
        row.addWidget(self.btn_train)

        self.btn_stop = QPushButton("■  Detener")
        self.btn_stop.setStyleSheet(f"background-color: {C['red']};")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._detener)
        row.addWidget(self.btn_stop)

        row.addWidget(sep())

        btn_reset = QPushButton("Reiniciar pesos")
        btn_reset.setStyleSheet(
            f"background-color: {C['bg2']}; border: 1px solid {C['border']}; color: {C['text']};")
        btn_reset.clicked.connect(self._reiniciar)
        row.addWidget(btn_reset)

        row.addStretch()
        self.lbl_estado = QLabel("")
        self.lbl_estado.setStyleSheet(f"color: {C['muted']};")
        row.addWidget(self.lbl_estado)

        return frame

    # ── Tabla de pesos ─────────────────────────────────────────────────────────

    def _make_weight_table(self):
        outer = QWidget()
        row   = QHBoxLayout(outer)
        row.setSpacing(6)
        row.setContentsMargins(0, 0, 0, 0)

        specs = [
            ("W1  entrada → oculta", "W1", 2, 4,
             ["a", "b"],              ["n₀","n₁","n₂","n₃"]),
            ("b1  sesgos oculta",    "b1", 1, 4,
             [""],                    ["n₀","n₁","n₂","n₃"]),
            ("W2  oculta → salida",  "W2", 4, 1,
             ["n₀","n₁","n₂","n₃"],  ["out"]),
            ("b2  sesgo salida",     "b2", 1, 1,
             [""],                    ["out"]),
        ]

        for titulo, key, nfilas, ncols, rlabels, clabels in specs:
            gb   = QGroupBox(titulo)
            grid = QGridLayout(gb)
            grid.setSpacing(3)

            # Cabecera de columnas
            for c, cl in enumerate(clabels):
                lbl = QLabel(cl)
                lbl.setStyleSheet(f"color: {C['muted']}; font-size: 8pt;")
                lbl.setAlignment(Qt.AlignCenter)
                grid.addWidget(lbl, 0, c + 1)

            for r in range(nfilas):
                # Etiqueta de fila
                rl = QLabel(rlabels[r % len(rlabels)] if rlabels else "")
                rl.setStyleSheet(f"color: {C['muted']}; font-size: 8pt;")
                rl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                grid.addWidget(rl, r + 1, 0)

                for c in range(ncols):
                    e = QLineEdit()
                    e.setFixedWidth(72)
                    e.setAlignment(Qt.AlignCenter)
                    e.editingFinished.connect(
                        lambda k=key, r=r, c=c: self._aplicar_peso(k, r, c))
                    grid.addWidget(e, r + 1, c + 1)
                    self._entries[(key, r, c)] = e

            row.addWidget(gb)

        return outer

    # ── Gráfica de pérdida ─────────────────────────────────────────────────────

    def _make_chart(self):
        self.series = QLineSeries()
        pen = QPen(QColor(C["accent"]), 2)
        self.series.setPen(pen)

        chart = QChart()
        chart.addSeries(self.series)
        chart.setBackgroundBrush(QBrush(QColor(C["bg2"])))
        chart.setPlotAreaBackgroundBrush(QBrush(QColor(C["bg"])))
        chart.setPlotAreaBackgroundVisible(True)
        chart.legend().hide()
        chart.setTitle("Pérdida por época (MSE)")
        chart.setTitleBrush(QBrush(QColor(C["text"])))
        chart.setMargins(__import__("PySide6.QtCore", fromlist=["QMargins"]).QMargins(10, 4, 10, 4))

        self.axis_x = QValueAxis()
        self.axis_x.setTitleText("Época")
        self.axis_x.setLabelsBrush(QBrush(QColor(C["muted"])))
        self.axis_x.setTitleBrush(QBrush(QColor(C["muted"])))
        self.axis_x.setGridLinePen(QPen(QColor(C["border"])))
        self.axis_x.setLinePen(QPen(QColor(C["border"])))
        self.axis_x.setRange(0, 1)

        self.axis_y = QValueAxis()
        self.axis_y.setTitleText("MSE")
        self.axis_y.setLabelsBrush(QBrush(QColor(C["muted"])))
        self.axis_y.setTitleBrush(QBrush(QColor(C["muted"])))
        self.axis_y.setGridLinePen(QPen(QColor(C["border"])))
        self.axis_y.setLinePen(QPen(QColor(C["border"])))
        self.axis_y.setRange(0, 1)

        chart.addAxis(self.axis_x, Qt.AlignBottom)
        chart.addAxis(self.axis_y, Qt.AlignLeft)
        self.series.attachAxis(self.axis_x)
        self.series.attachAxis(self.axis_y)

        view = QChartView(chart)
        view.setRenderHint(QPainter.Antialiasing)
        return view

    # ── Panel de prueba ────────────────────────────────────────────────────────

    def _make_test_panel(self):
        frame = QFrame()
        frame.setStyleSheet(f"background-color: {C['bg2']}; border-radius: 6px;")
        row = QHBoxLayout(frame)
        row.setContentsMargins(14, 8, 14, 8)

        lbl_titulo = QLabel("Probar:")
        lbl_titulo.setStyleSheet(f"font-weight: bold; color: {C['text']};")
        row.addWidget(lbl_titulo)

        self.inp_a = QLineEdit("3"); self.inp_a.setFixedWidth(55)
        self.inp_a.setAlignment(Qt.AlignCenter)
        row.addWidget(self.inp_a)
        row.addWidget(QLabel("+"))
        self.inp_b = QLineEdit("7"); self.inp_b.setFixedWidth(55)
        self.inp_b.setAlignment(Qt.AlignCenter)
        row.addWidget(self.inp_b)
        row.addWidget(QLabel("="))

        self.lbl_pred = QLabel("?")
        self.lbl_pred.setStyleSheet(
            f"color: {C['accent']}; font-size: 14pt; font-weight: bold; min-width: 90px;")
        self.lbl_pred.setAlignment(Qt.AlignCenter)
        row.addWidget(self.lbl_pred)

        btn_calc = QPushButton("Calcular")
        btn_calc.setStyleSheet(f"background-color: {C['accent']};")
        btn_calc.clicked.connect(self._calcular)
        row.addWidget(btn_calc)

        self.lbl_error = QLabel("")
        self.lbl_error.setStyleSheet(f"color: {C['muted']};")
        row.addWidget(self.lbl_error)
        row.addStretch()

        return frame

    # ── Sincronización de la tabla ─────────────────────────────────────────────

    def _refrescar_tabla(self):
        for r in range(2):
            for c in range(4):
                self._entries[("W1", r, c)].setText(f"{self.red.W1[r, c]:+.4f}")
        for c in range(4):
            self._entries[("b1", 0, c)].setText(f"{self.red.b1[c]:+.4f}")
        for r in range(4):
            self._entries[("W2", r, 0)].setText(f"{self.red.W2[r, 0]:+.4f}")
        self._entries[("b2", 0, 0)].setText(f"{self.red.b2[0]:+.4f}")

    def _aplicar_peso(self, key, r, c):
        try:
            val = float(self._entries[(key, r, c)].text())
            if   key == "W1": self.red.W1[r, c]  = val
            elif key == "b1": self.red.b1[c]      = val
            elif key == "W2": self.red.W2[r, 0]   = val
            elif key == "b2": self.red.b2[0]       = val
            self.canvas.update()
        except ValueError:
            pass

    # ── Acciones ──────────────────────────────────────────────────────────────

    def _generar_datos(self):
        try:
            n = int(self.inp_n.text())
        except ValueError:
            n = 5000
        self.datos = generar_datos(n)
        self._set_estado(f"{n} ejemplos generados", C["green"])

    def _entrenar(self):
        if self.datos is None:
            self._set_estado("Genera los datos primero", C["red"])
            return
        try:
            epocas = int(self.inp_epocas.text())
            lr     = float(self.inp_lr.text())
        except ValueError:
            self._set_estado("Valores inválidos", C["red"])
            return

        self.btn_train.setEnabled(False)
        self.btn_stop.setEnabled(True)

        self.worker = Worker(self.red, self.datos, epocas, lr)
        self.thread = QThread()
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.epoch_done.connect(self._on_epoch)
        self.worker.finished.connect(self._on_finished)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)

        self.thread.start()

    def _detener(self):
        if self.worker:
            self.worker.stop()

    def _reiniciar(self):
        self.red.__init__()
        self.perdidas.clear()
        self.series.clear()
        self.axis_x.setRange(0, 1)
        self.axis_y.setRange(0, 1)
        self._refrescar_tabla()
        self.canvas.set_activaciones(None)
        self.lbl_pred.setText("?")
        self.lbl_pred.setStyleSheet(
            f"color: {C['accent']}; font-size: 14pt; font-weight: bold; min-width: 90px;")
        self.lbl_error.setText("")
        self._set_estado("Pesos reiniciados al azar", C["muted"])

    def _calcular(self):
        try:
            a = float(self.inp_a.text())
            b = float(self.inp_b.text())
        except ValueError:
            return
        pred = self.red.predecir(np.array([[a, b]]))[0, 0]
        real = a + b
        err  = abs(pred - real)

        color = C["green"] if err < 0.5 else C["red"]
        self.lbl_pred.setText(f"{pred:.4f}")
        self.lbl_pred.setStyleSheet(
            f"color: {color}; font-size: 14pt; font-weight: bold; min-width: 90px;")
        self.lbl_error.setText(f"Real: {real:.4f}   Error: {err:.4f}")

        self.canvas.set_activaciones([
            [a, b],
            list(self.red._a1[0]),
            [pred],
        ])

    # ── Slots del worker ──────────────────────────────────────────────────────

    def _on_epoch(self, e: int, total: int, loss: float):
        self.perdidas.append(loss)
        self.series.append(QPointF(e, loss))
        self.axis_x.setRange(1, max(e, 2))
        self.axis_y.setRange(0, max(self.perdidas) * 1.1)
        self._set_estado(f"Época {e}/{total}   MSE: {loss:.6f}", C["text"])

        if e % 5 == 0 or e == total:
            self._refrescar_tabla()
            self.canvas.update()

    def _on_finished(self):
        self.btn_train.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self._set_estado("Entrenamiento completado", C["green"])
        self._refrescar_tabla()
        self.canvas.update()

    def _set_estado(self, msg: str, color: str):
        self.lbl_estado.setText(msg)
        self.lbl_estado.setStyleSheet(f"color: {color};")


# ── Punto de entrada ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
