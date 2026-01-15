import sys
import os
import locale
import logging
from pathlib import Path

# --- 1. CONFIGURACIÓN CRÍTICA DE DLLs PARA WINDOWS ---
def setup_r_environment():
    """Configura el entorno de Windows para encontrar las DLLs de R."""
    r_home = os.environ.get("R_HOME")
    if not r_home:
        potential_path = r"C:\Users\fbacilio\AppData\Local\Programs\R\R-4.5.1"
        if os.path.exists(potential_path):
            r_home = potential_path
            os.environ["R_HOME"] = r_home
            print(f"R_HOME configurado manualmente a: {r_home}")
    
    if r_home:
        r_bin = os.path.join(r_home, "bin", "x64")
        if os.path.exists(r_bin):
            if r_bin not in os.environ["PATH"]:
                os.environ["PATH"] = r_bin + os.pathsep + os.environ["PATH"]
                print(f"Añadido al PATH: {r_bin}")
            try:
                os.add_dll_directory(r_bin)
                print("Directorio DLL registrado correctamente.")
            except AttributeError:
                pass
        else:
            print(f"Advertencia: No se encontró la carpeta bin/x64 en {r_home}")
    else:
        print("No se pudo detectar R_HOME. Si Rpy2 falla, verifica la instalación de R.")

setup_r_environment()

# --- 2. CONFIGURACIÓN DE CODIFICACIÓN ---
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ['LANG'] = 'en_US.UTF-8'

# --- 3. PARCHE DE EMERGENCIA PARA RPY2 ---
try:
    import rpy2.rinterface_lib.conversion as rpy2_conversion
    import cffi

    _original_cchar_to_str = rpy2_conversion._cchar_to_str

    def _safe_cchar_to_str(c, encoding):
        try:
            return _original_cchar_to_str(c, encoding)
        except UnicodeDecodeError:
            try:
                s = rpy2_conversion.ffi.string(c)
                return s.decode('cp1252', errors='replace')
            except:
                return "<error_codificacion>"

    rpy2_conversion._cchar_to_str = _safe_cchar_to_str
    print("Parche de codificación aplicado.")

except Exception as e:
    print(f"No se pudo aplicar parche: {e}")

# --- 4. IMPORTS PRINCIPALES ---
import pandas as pd
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QPushButton, QTextEdit, 
                             QVBoxLayout, QWidget, QFileDialog, QCalendarWidget, 
                             QHBoxLayout, QLabel, QDateEdit, QTabWidget, QTextBrowser,
                             QLineEdit, QGroupBox, QFormLayout, QScrollArea)
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import mplcursors
from scipy import stats as scipy_stats
from statsmodels.stats.multicomp import MultiComparison
from reportlab.lib.pagesizes import letter
from reportlab.platypus import Table, TableStyle
from reportlab.lib import colors
from report_layout_improved import generate_report_pdf
import datetime

# --- 5. CONFIGURACIÓN CALLBACKS RPY2 ---
import rpy2.rinterface_lib.callbacks as rcb

def safe_console_write(s):
    try:
        if isinstance(s, bytes):
            s = s.decode('utf-8', errors='replace')
    except:
        pass

rcb.consolewrite_print = safe_console_write
rcb.consolewrite_warnerror = safe_console_write
logging.getLogger('rpy2.rinterface_lib.callbacks').setLevel(logging.ERROR)

# --- 6. INICIALIZACIÓN DE R ---
import rpy2.robjects as robjects
from rpy2.robjects import pandas2ri, conversion
from rpy2.robjects.conversion import localconverter
from rpy2.robjects.packages import importr

stats = None

def init_r_libraries():
    global stats
    try:
        if os.name == 'nt':
            try: robjects.r('sink("NUL")') 
            except: pass

        print("Intentando cargar librería 'stats' en R...")
        robjects.r('library(stats)')
        stats = importr('stats')
        print("Librería 'stats' cargada exitosamente.")
        robjects.r('options(warn=-1)')
        
    except Exception as e:
        print(f"Error cargando librerías R: {e}")
        class StatsFallback:
            def __getattr__(self, name):
                r_name = name.replace('_', '.')
                try: return robjects.r[r_name]
                except: return None
        stats = StatsFallback()

init_r_libraries()

class ANOVAApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.anova_results = None
        self.bonferroni_results = None
        self.data = None
        self.date = datetime.date.today()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Sistema de Análisis Estadístico ANOVA - Versión Profesional')
        self.setGeometry(100, 100, 1200, 800)

        # Widget principal con scroll
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll.setWidget(scroll_widget)
        self.setCentralWidget(scroll)

        main_layout = QVBoxLayout(scroll_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # --- SECCIÓN: INFORMACIÓN DEL REPORTE ---
        info_group = QGroupBox("Información del Reporte")
        info_group.setStyleSheet("QGroupBox { font-weight: bold; font-size: 12pt; }")
        info_layout = QFormLayout()
        info_layout.setSpacing(10)
        
        self.codigo_reporte = QLineEdit()
        self.codigo_reporte.setPlaceholderText("Ej: REP-ANOVA-001")
        info_layout.addRow("Código del Reporte:", self.codigo_reporte)
        
        self.cliente_area = QLineEdit()
        self.cliente_area.setPlaceholderText("Ej: Área de Calidad")
        info_layout.addRow("Cliente/Área:", self.cliente_area)
        
        self.proyecto_ensayo = QLineEdit()
        self.proyecto_ensayo.setPlaceholderText("Ej: Validación de Proceso")
        info_layout.addRow("Proyecto/Ensayo:", self.proyecto_ensayo)
        
        self.responsable = QLineEdit()
        self.responsable.setPlaceholderText("Ej: Ing. Juan Pérez")
        info_layout.addRow("Responsable del Ensayo:", self.responsable)
        
        self.norma_metodo = QLineEdit()
        self.norma_metodo.setPlaceholderText("Ej: ISO 17025:2017")
        info_layout.addRow("Norma/Método:", self.norma_metodo)
        
        date_layout = QHBoxLayout()
        self.date_edit = QDateEdit(calendarPopup=True)
        self.date_edit.setDate(self.date)
        self.date_edit.setCalendarWidget(QCalendarWidget())
        self.date_edit.dateChanged.connect(self.update_date)
        date_layout.addWidget(self.date_edit)
        date_layout.addStretch()
        info_layout.addRow("Fecha:", date_layout)
        
        info_group.setLayout(info_layout)
        main_layout.addWidget(info_group)

        # --- SECCIÓN: CARGA DE DATOS ---
        data_group = QGroupBox("Carga de Datos")
        data_group.setStyleSheet("QGroupBox { font-weight: bold; font-size: 12pt; }")
        data_layout = QVBoxLayout()
        
        self.btn_load = QPushButton('📂 Cargar Archivo Excel')
        self.btn_load.setMinimumHeight(40)
        self.btn_load.clicked.connect(self.load_data)
        data_layout.addWidget(self.btn_load)
        
        self.data_info_label = QLabel("No se han cargado datos")
        self.data_info_label.setStyleSheet("color: #999; font-style: italic;")
        data_layout.addWidget(self.data_info_label)
        
        data_group.setLayout(data_layout)
        main_layout.addWidget(data_group)

        # --- SECCIÓN: TABS DE RESULTADOS ---
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("QTabWidget::pane { border: 2px solid #0078D4; }")
        
        # Tab 1: Visualización
        self.viz_tab = QWidget()
        viz_layout = QVBoxLayout(self.viz_tab)
        self.figure = Figure(figsize=(10, 6))
        self.canvas = FigureCanvas(self.figure)
        viz_layout.addWidget(self.canvas)
        self.tab_widget.addTab(self.viz_tab, "📊 Visualización")
        
        # Tab 2: Resultados ANOVA
        self.anova_tab = QWidget()
        anova_layout = QVBoxLayout(self.anova_tab)
        self.anova_text = QTextBrowser()
        self.anova_text.setStyleSheet("font-family: 'Courier New'; font-size: 10pt;")
        anova_layout.addWidget(self.anova_text)
        self.tab_widget.addTab(self.anova_tab, "📈 ANOVA")
        
        # Tab 3: Bonferroni
        self.bonf_tab = QWidget()
        bonf_layout = QVBoxLayout(self.bonf_tab)
        
        self.btn_bonferroni = QPushButton('▶️ Ejecutar Prueba de Bonferroni')
        self.btn_bonferroni.setMinimumHeight(40)
        self.btn_bonferroni.clicked.connect(self.run_bonferroni)
        bonf_layout.addWidget(self.btn_bonferroni)
        
        self.bonferroni_results_text = QTextBrowser()
        self.bonferroni_results_text.setStyleSheet("font-family: 'Courier New'; font-size: 10pt;")
        bonf_layout.addWidget(self.bonferroni_results_text)
        self.tab_widget.addTab(self.bonf_tab, "🔬 Bonferroni")
        
        # Tab 4: Normalidad
        self.norm_tab = QWidget()
        norm_layout = QVBoxLayout(self.norm_tab)
        self.normality_text = QTextBrowser()
        self.normality_text.setStyleSheet("font-family: 'Courier New'; font-size: 10pt;")
        norm_layout.addWidget(self.normality_text)
        self.tab_widget.addTab(self.norm_tab, "📋 Normalidad")
        
        main_layout.addWidget(self.tab_widget)

        # --- SECCIÓN: GENERACIÓN DE REPORTE ---
        report_group = QGroupBox("Generación de Reporte")
        report_group.setStyleSheet("QGroupBox { font-weight: bold; font-size: 12pt; }")
        report_layout = QVBoxLayout()
        
        self.btn_report = QPushButton('📄 Generar Reporte PDF Profesional')
        self.btn_report.setMinimumHeight(50)
        self.btn_report.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-size: 14pt;
                font-weight: bold;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.btn_report.clicked.connect(self.generate_report)
        report_layout.addWidget(self.btn_report)
        
        report_group.setLayout(report_layout)
        main_layout.addWidget(report_group)

        # Estilo general
        self.setStyleSheet("""
            QMainWindow { 
                background-color: #f5f5f5; 
            }
            QGroupBox {
                background-color: white;
                border: 2px solid #0078D4;
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
                color: #0078D4;
            }
            QPushButton { 
                background-color: #0078D4; 
                color: #FFFFFF; 
                padding: 10px; 
                border-radius: 6px; 
                border: none;
                font-size: 11pt;
            }
            QPushButton:hover { 
                background-color: #005EA6; 
            }
            QLineEdit, QDateEdit {
                background-color: white;
                border: 2px solid #ccc;
                border-radius: 4px;
                padding: 8px;
                font-size: 10pt;
            }
            QLineEdit:focus, QDateEdit:focus {
                border: 2px solid #0078D4;
            }
            QTextEdit, QTextBrowser { 
                background-color: white; 
                border: 2px solid #ddd; 
                border-radius: 4px;
                padding: 10px;
            }
            QTabWidget::pane { 
                border-top: 2px solid #0078D4; 
                background: white;
            }
            QTabBar::tab { 
                background: #e0e0e0; 
                color: #333; 
                padding: 12px 20px; 
                border: 1px solid #ccc;
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
            }
            QTabBar::tab:selected { 
                background: #0078D4; 
                color: #FFFFFF; 
            }
            QLabel {
                color: #333;
                font-size: 10pt;
            }
        """)

    def update_date(self, date):
        self.date = date

    def load_data(self):
        options = QFileDialog.Options()
        fileName, _ = QFileDialog.getOpenFileName(self, "Abrir Archivo Excel", "", 
                                                   "Excel Files (*.xls *.xlsx)", 
                                                   options=options)
        if fileName:
            try:
                self.data = pd.read_excel(fileName)
                self.data = self.data.dropna(how='all', axis=0)
                self.data = self.data.dropna(how='all', axis=1)
                
                info_text = f"✅ Datos cargados exitosamente\n"
                info_text += f"📊 Dimensiones: {self.data.shape[0]} filas × {self.data.shape[1]} columnas\n"
                info_text += f"📋 Columnas: {', '.join(self.data.columns)}"
                self.data_info_label.setText(info_text)
                self.data_info_label.setStyleSheet("color: #28a745; font-weight: bold;")
                
                self.run_anova()
                self.plot_data()
                self.run_shapiro()
            except Exception as e:
                self.data_info_label.setText(f"❌ Error al cargar archivo: {e}")
                self.data_info_label.setStyleSheet("color: #dc3545; font-weight: bold;")

    def plot_data(self):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        try:
            bp = self.data.boxplot(ax=ax, patch_artist=True, return_type='dict')
            self._apply_box_colors(bp, len(self.data.columns))
            ax.set_ylabel('Valores', fontsize=12, fontweight='bold')
            ax.set_xlabel('Tratamientos', fontsize=12, fontweight='bold')
            ax.set_title('Diagrama de Cajas por Tratamiento', fontsize=14, fontweight='bold', pad=20)
            ax.grid(True, alpha=0.3, linestyle='--')
            
            # Añadir puntos de datos
            for i, column in enumerate(self.data.columns):
                y = self.data[column].dropna()
                x = np.random.normal(i + 1, 0.04, size=len(y))
                outliers, extremes = self.classify_outliers(y)
                
                normal_indices = ~outliers & ~extremes
                ax.scatter(x[normal_indices], y[normal_indices], s=30, c='#0078D4', marker="o", alpha=0.6, label='Normal' if i == 0 else '')
                ax.scatter(x[outliers & ~extremes], y[outliers & ~extremes], s=60, c='orange', marker="o", alpha=0.8, label='Atípico' if i == 0 else '')
                ax.scatter(x[extremes], y[extremes], s=100, c='red', marker="*", alpha=1.0, label='Extremo' if i == 0 else '')
            
            ax.legend(loc='best', framealpha=0.9)
            self.figure.tight_layout()
        except Exception as e:
            print(f"Error en boxplot: {e}")
        
        self.canvas.draw()

    def classify_outliers(self, data):
        q1 = data.quantile(0.25)
        q3 = data.quantile(0.75)
        iqr = q3 - q1
        outliers = (data > q3 + 1.5 * iqr) | (data < q1 - 1.5 * iqr)
        extremes = (data > q3 + 3 * iqr) | (data < q1 - 3 * iqr)
        return outliers, extremes

    def _apply_box_colors(self, boxplot_artists, count):
        cmap = plt.get_cmap('tab20')
        colors_list = [cmap(i % cmap.N) for i in range(count)]
        for box, color in zip(boxplot_artists.get('boxes', []), colors_list):
            box.set_facecolor(color)
            box.set_edgecolor('black')
            box.set_linewidth(1.5)

    def run_anova(self):
        try:
            df_long = self.data.melt(var_name='treatment', value_name='score')
            df_long['id'] = df_long.groupby('treatment').cumcount() + 1
            
            robjects.r('if (!require("ez")) install.packages("ez", repos="https://cloud.r-project.org")')
            robjects.r('library(ez)')
            robjects.r('options(contrasts = c("contr.sum", "contr.poly"))')
            
            with localconverter(robjects.default_converter + pandas2ri.converter):
                df_r = conversion.py2rpy(df_long)
            
            robjects.r.assign("df_r", df_r)
            robjects.r('df_r$treatment <- as.factor(df_r$treatment)')
            robjects.r('df_r$id <- as.factor(df_r$id)')
            
            anova_results = robjects.r('''
                ezANOVA(data = df_r, dv = .(score), wid = .(id), within = .(treatment), type = 3, detailed = TRUE)
            ''')
            self.anova_results = anova_results

            output_text = "╔═══════════════════════════════════════════════════════════╗\n"
            output_text += "║         RESULTADOS ANOVA (MEDIDAS REPETIDAS)              ║\n"
            output_text += "╚═══════════════════════════════════════════════════════════╝\n\n"
            
            output_text += "HIPÓTESIS:\n"
            output_text += "H₀: No existen diferencias significativas entre los tratamientos\n"
            output_text += "H₁: Al menos un tratamiento difiere significativamente\n"
            output_text += "Nivel de significancia: α = 0.05\n\n"

            def extract_and_format(r_obj, key, title):
                try:
                    if hasattr(r_obj, 'rx2'):
                        try:
                            item = r_obj.rx2(key)
                        except:
                            return ""
                    else:
                        item = r_obj.get(key)
                    
                    if item is None: return ""

                    with localconverter(robjects.default_converter + pandas2ri.converter):
                        pd_item = conversion.rpy2py(item)
                    
                    if isinstance(pd_item, pd.DataFrame):
                        return f"╭─── {title} ───╮\n{pd_item.to_string()}\n\n"
                    else:
                        return f"╭─── {title} ───╮\n{str(pd_item)}\n\n"
                except Exception as e:
                    return f"Error extrayendo {title}: {e}\n"

            output_text += extract_and_format(anova_results, 'ANOVA', "Tabla ANOVA")
            output_text += extract_and_format(anova_results, "Mauchly's Test for Sphericity", "Test de Esfericidad de Mauchly")
            output_text += extract_and_format(anova_results, "Sphericity Corrections", "Correcciones de Esfericidad")

            # Extraer p-value y añadir conclusión
            try:
                with localconverter(robjects.default_converter + pandas2ri.converter):
                    anova_table = conversion.rpy2py(anova_results.rx2('ANOVA'))
                    if 'p' in anova_table.columns:
                        p_value = anova_table['p'].iloc[0]
                        output_text += "\n" + "="*60 + "\n"
                        output_text += "CONCLUSIÓN DEL ANOVA:\n"
                        if p_value < 0.05:
                            output_text += f"✓ Se rechaza H₀ (p = {p_value:.5f} < 0.05)\n"
                            output_text += "Existe evidencia estadística de diferencias significativas entre tratamientos.\n"
                        else:
                            output_text += f"✗ No se rechaza H₀ (p = {p_value:.5f} ≥ 0.05)\n"
                            output_text += "No hay evidencia estadística de diferencias significativas entre tratamientos.\n"
                        output_text += "="*60 + "\n"
            except:
                pass

            self.anova_text.setText(output_text)

        except Exception as e:
            self.anova_text.setText(f"❌ Error en ANOVA: {e}")

    def run_bonferroni(self):
        if self.anova_results is not None:
            try:
                output_text = "╔═══════════════════════════════════════════════════════════╗\n"
                output_text += "║           PRUEBA POST-HOC DE BONFERRONI                   ║\n"
                output_text += "╚═══════════════════════════════════════════════════════════╝\n\n"
                
                output_text += "HIPÓTESIS PARA CADA COMPARACIÓN:\n"
                output_text += "H₀: No hay diferencia significativa entre los dos tratamientos\n"
                output_text += "H₁: Existe diferencia significativa entre los dos tratamientos\n"
                output_text += "Corrección de Bonferroni aplicada para comparaciones múltiples\n\n"
                
                df_long = self.data.melt(var_name='treatment', value_name='value')
                mc = MultiComparison(df_long['value'], df_long['treatment'])
                res = mc.allpairtest(scipy_stats.ttest_ind, method='bonf')[0]
                self.bonferroni_results = res
                
                # Formatear resultados en tabla
                output_text += "╭─── Tabla de Comparaciones Pareadas ───╮\n\n"
                output_text += str(res) + "\n\n"
                
                # Añadir conclusiones específicas
                output_text += "="*60 + "\n"
                output_text += "INTERPRETACIÓN DE RESULTADOS:\n\n"
                
                # Extraer datos de la tabla
                lines = str(res).split('\n')
                comparisons_started = False
                for line in lines:
                    if 'reject' in line.lower() or comparisons_started:
                        comparisons_started = True
                        if line.strip() and not line.startswith('='):
                            parts = line.split()
                            if len(parts) >= 3:
                                try:
                                    reject = 'True' in line or 'reject' in line.lower()
                                    output_text += f"• Comparación: {parts[0]} vs {parts[1]}\n"
                                    if reject:
                                        output_text += "  ✓ Diferencia SIGNIFICATIVA detectada\n"
                                    else:
                                        output_text += "  ✗ No hay diferencia significativa\n"
                                    output_text += "\n"
                                except:
                                    pass
                
                output_text += "="*60 + "\n"
                
                self.bonferroni_results_text.setText(output_text)
                self.anova_text.append("\n✅ Prueba de Bonferroni completada - Ver pestaña Bonferroni")
            except Exception as e:
                self.bonferroni_results_text.setText(f"❌ Error: {e}")
        else:
            self.bonferroni_results_text.setText("⚠️ Primero debe ejecutar el ANOVA cargando datos.")

    def _extract_shapiro_stats(self, res):
        """Método robusto para extraer W y P-value sin importar el tipo de objeto."""
        w_val, p_val = None, None
        
        def clean_val(v):
            if hasattr(v, '__len__') and not isinstance(v, (str, float, int)):
                return v[0]
            return v

        try:
            w_val = clean_val(res.rx2('statistic'))
            p_val = clean_val(res.rx2('p.value'))
            return w_val, p_val
        except AttributeError:
            pass

        try:
            w_val = clean_val(res['statistic'])
            p_val = clean_val(res['p.value'])
            return w_val, p_val
        except (KeyError, TypeError, IndexError):
            pass

        try:
            w_val = clean_val(res[0])
            p_val = clean_val(res[1])
            return w_val, p_val
        except (IndexError, TypeError):
            pass
            
        return None, None

    def run_shapiro(self):
        results = "╔═══════════════════════════════════════════════════════════╗\n"
        results += "║        TEST DE NORMALIDAD (SHAPIRO-WILK)                  ║\n"
        results += "╚═══════════════════════════════════════════════════════════╝\n\n"
        
        results += "HIPÓTESIS:\n"
        results += "H₀: Los datos siguen una distribución normal\n"
        results += "H₁: Los datos NO siguen una distribución normal\n"
        results += "Nivel de significancia: α = 0.05\n\n"
        results += "="*60 + "\n\n"
        
        all_normal = True
        for col in self.data.columns:
            try:
                p_val = None
                w_val = None
                with localconverter(robjects.default_converter + pandas2ri.converter):
                    r_col = conversion.py2rpy(self.data[col].dropna())
                    
                    if stats and hasattr(stats, 'shapiro_test'):
                         res = stats.shapiro_test(r_col)
                    elif 'shapiro.test' in robjects.r:
                         res = robjects.r['shapiro.test'](r_col)
                    else:
                        robjects.r.assign('temp_col', r_col)
                        res = robjects.r('shapiro.test(temp_col)')

                w_val, p_val = self._extract_shapiro_stats(res)

                if p_val is not None and w_val is not None:
                    results += f"Tratamiento: {col}\n"
                    results += f"  W-statistic = {w_val:.4f}\n"
                    results += f"  p-value = {p_val:.5f}\n"
                    if p_val >= 0.05:
                        results += "  ✓ CUMPLE normalidad (p ≥ 0.05)\n"
                    else:
                        results += "  ✗ NO CUMPLE normalidad (p < 0.05)\n"
                        all_normal = False
                    results += "\n"
                else:
                    results += f"{col}: No se pudo extraer estadísticos\n\n"
                    
            except Exception as e:
                results += f"Error en {col}: {e}\n\n"
        
        results += "="*60 + "\n"
        results += "CONCLUSIÓN GENERAL:\n"
        if all_normal:
            results += "✓ Todos los tratamientos cumplen con el supuesto de normalidad.\n"
            results += "  El ANOVA paramétrico es apropiado para estos datos.\n"
        else:
            results += "✗ Uno o más tratamientos NO cumplen con normalidad.\n"
            results += "  Considerar pruebas no paramétricas o transformación de datos.\n"
        results += "="*60 + "\n"
        self.normality_text.setText(results)

    def generate_report(self):
        # Validar campos obligatorios
        if not self.codigo_reporte.text().strip():
            self.data_info_label.setText("⚠️ Debe ingresar el Código del Reporte")
            self.data_info_label.setStyleSheet("color: #ff9800; font-weight: bold;")
            return
        
        if not self.cliente_area.text().strip():
            self.data_info_label.setText("⚠️ Debe ingresar Cliente/Área")
            self.data_info_label.setStyleSheet("color: #ff9800; font-weight: bold;")
            return
            
        if self.data is None or self.anova_results is None:
            self.data_info_label.setText("⚠️ No hay datos suficientes para generar el reporte")
            self.data_info_label.setStyleSheet("color: #ff9800; font-weight: bold;")
            return

        try:
            def extract_r_table(r_obj, key):
                if hasattr(r_obj, 'rx2'):
                    try:
                        item = r_obj.rx2(key)
                    except Exception:
                        return None
                else:
                    item = r_obj.get(key)

                if item is None:
                    return None

                with localconverter(robjects.default_converter + pandas2ri.converter):
                    pd_item = conversion.rpy2py(item)
                if isinstance(pd_item, pd.DataFrame):
                    return pd_item.round(4)
                return None

            anova_tables = []
            table_anova = extract_r_table(self.anova_results, 'ANOVA')
            if table_anova is not None:
                anova_tables.append(("Tabla ANOVA", table_anova))
            table_mauchly = extract_r_table(self.anova_results, "Mauchly's Test for Sphericity")
            if table_mauchly is not None:
                anova_tables.append(("Test de esfericidad de Mauchly", table_mauchly))
            table_corr = extract_r_table(self.anova_results, "Sphericity Corrections")
            if table_corr is not None:
                anova_tables.append(("Correcciones de esfericidad", table_corr))

            # Generar gráfico con mejor calidad
            fig, ax = plt.subplots(figsize=(8, 5))
            bp = self.data.boxplot(ax=ax, patch_artist=True, return_type='dict')
            self._apply_box_colors(bp, len(self.data.columns))
            ax.set_ylabel('Valores', fontsize=10)
            ax.set_xlabel('Tratamientos', fontsize=10)
            ax.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig('temp_boxplot.png', dpi=150, bbox_inches='tight')
            plt.close()

            shapiro_rows = []
            normal = True
            for col in self.data.columns:
                try:
                    with localconverter(robjects.default_converter + pandas2ri.converter):
                        r_col = conversion.py2rpy(self.data[col].dropna())

                        if stats and hasattr(stats, 'shapiro_test'):
                            res = stats.shapiro_test(r_col)
                        else:
                            robjects.r.assign('temp_col_rep', r_col)
                            res = robjects.r('shapiro.test(temp_col_rep)')

                    w, p = self._extract_shapiro_stats(res)

                    if p is not None:
                        if p < 0.05:
                            normal = False
                        shapiro_rows.append({
                            "column": str(col),
                            "w": f"{w:.4f}",
                            "p": f"{p:.5g}",
                            "note": "Cumple normalidad (p≥0.05)" if p >= 0.05 else "No cumple normalidad (p<0.05)",
                        })
                    else:
                        shapiro_rows.append({
                            "column": str(col),
                            "w": "—",
                            "p": "—",
                            "note": "No se pudo calcular",
                        })
                except Exception as e:
                    shapiro_rows.append({
                        "column": str(col),
                        "w": "—",
                        "p": "—",
                        "note": f"Error: {str(e)[:30]}",
                    })

            conc = "Los datos cumplen con el supuesto de normalidad" if normal else "Los datos NO cumplen con el supuesto de normalidad"
            report_date = self.date.strftime("%Y-%m-%d") if hasattr(self.date, "strftime") else str(self.date)

            # Preparar datos de Bonferroni en formato tabla
            bonferroni_data = None
            if self.bonferroni_results is not None:
                try:
                    bonf_str = str(self.bonferroni_results)
                    lines = bonf_str.split('\n')
                    
                    bonferroni_data = [["Grupo 1", "Grupo 2", "Estadístico", "p-valor", "p-val (Bonf)", "Rechaza H₀"]]
                    
                    for line in lines:
                        if line.strip() and not line.startswith('=') and not 'group1' in line.lower():
                            parts = [p.strip() for p in line.split() if p.strip()]
                            if len(parts) >= 6:
                                try:
                                    bonferroni_data.append([
                                        parts[0],
                                        parts[1],
                                        parts[2],
                                        parts[3],
                                        parts[4],
                                        parts[5]
                                    ])
                                except:
                                    pass
                except Exception as e:
                    print(f"Error procesando Bonferroni para tabla: {e}")

            # Calcular estadísticas descriptivas
            desc_stats = self.data.describe().round(4)
            row_order = ["count", "mean", "std", "min", "25%", "50%", "75%", "max"]
            desc_stats = desc_stats.reindex(row_order)

            desc_table = [["Estadístico"] + [str(c) for c in desc_stats.columns]]
            for idx, row in desc_stats.iterrows():
                desc_table.append(
                    [str(idx)] + [
                        f"{float(v):.4f}" if pd.notna(v) else "—"
                        for v in row.values
                    ]
                )
            
            # Construir contexto del reporte
            context = {
                "subtitle": "Análisis Estadístico de Medidas Repetidas",
                "cover_metadata": [
                    ("Código del reporte", self.codigo_reporte.text() or "No especificado"),
                    ("Versión", "2.0"),
                    ("Fecha de emisión", report_date),
                ],
                "cover_note": "Este documento presenta los resultados del análisis ANOVA de medidas repetidas, incluyendo hipótesis, pruebas de normalidad, comparaciones post-hoc y visualizaciones. El análisis fue realizado conforme a estándares estadísticos internacionales.",
                "report_metadata": [
                    ("Cliente / Área", self.cliente_area.text() or "No especificado"),
                    ("Proyecto / Ensayo", self.proyecto_ensayo.text() or "No especificado"),
                    ("Responsable del ensayo", self.responsable.text() or "No especificado"),
                    ("Norma / Método", self.norma_metodo.text() or "ANOVA medidas repetidas"),
                    ("Fecha de muestreo", report_date),
                    ("Fecha de análisis", report_date),
                    ("Número de tratamientos", str(len(self.data.columns))),
                    ("Número de observaciones por tratamiento", str(self.data.shape[0])),
                ],
                "summary": f"Se realizó un análisis ANOVA de medidas repetidas con {len(self.data.columns)} tratamientos y {self.data.shape[0]} observaciones por tratamiento. {conc}. Se realizaron comparaciones múltiples mediante la prueba de Bonferroni para identificar diferencias específicas entre pares de tratamientos.",
                "descriptive_table": desc_table,
                "anova_tables": anova_tables,
                "bonferroni_data": bonferroni_data,
                "shapiro_rows": shapiro_rows,
                "normality_conclusion": conc,
                "boxplot_path": "temp_boxplot.png",
                "methodology": f"Se aplicó ANOVA de medidas repetidas (tipo III) utilizando el paquete 'ez' de R, siguiendo la metodología especificada en {self.norma_metodo.text() or 'procedimientos estándar'}. Se verificó el supuesto de normalidad mediante la prueba de Shapiro-Wilk (α=0.05) para cada tratamiento. Las comparaciones múltiples se realizaron mediante la corrección de Bonferroni para controlar el error tipo I en comparaciones pareadas.",
                "observations": "Se recomienda revisar los valores atípicos identificados en la visualización y considerar el contexto experimental al interpretar los resultados. Cualquier valor extremo debe ser verificado en el registro original de datos.",
                "annex": "Datos originales, código de análisis R/Python, y archivos de cálculo disponibles bajo solicitud al responsable del ensayo.",
                "signatory_tech": self.responsable.text() or "Responsable Técnico",
                "signatory_reviewer": "Revisor de Calidad",
                "signatory_approver": "Aprobador Final",
            }

            generate_report_pdf("report.pdf", context)
            self.data_info_label.setText("✅ Reporte PDF generado exitosamente: report.pdf")
            self.data_info_label.setStyleSheet("color: #28a745; font-weight: bold;")
        except Exception as e:
            import traceback
            self.data_info_label.setText(f"❌ Error generando reporte: {e}")
            self.data_info_label.setStyleSheet("color: #dc3545; font-weight: bold;")
            print(traceback.format_exc())


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = ANOVAApp()
    ex.show()
    sys.exit(app.exec_())
