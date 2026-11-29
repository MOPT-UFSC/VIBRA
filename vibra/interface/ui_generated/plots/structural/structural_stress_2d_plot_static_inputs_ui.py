# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'structural_stress_2d_plot_static_inputs.ui'
##
## Created by: Qt User Interface Compiler version 6.9.2
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QGridLayout,
    QHeaderView, QLabel, QLineEdit, QPushButton,
    QSizePolicy, QSpacerItem, QTreeWidget, QTreeWidgetItem,
    QWidget)

from vibra.interface.formatters.icons import Icon

class Ui_Form(object):
    def setupUi(self, Form):
        if not Form.objectName():
            Form.setObjectName(u"Form")
        Form.resize(430, 500)
        Form.setMinimumSize(QSize(0, 280))
        Form.setMaximumSize(QSize(16777215, 600))
        self.gridLayout_4 = QGridLayout(Form)
        self.gridLayout_4.setSpacing(4)
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.gridLayout_4.setContentsMargins(4, 4, 4, 4)
        self.frame = QFrame(Form)
        self.frame.setObjectName(u"frame")
        self.frame.setMinimumSize(QSize(0, 48))
        self.frame.setMaximumSize(QSize(16777215, 48))
        self.frame.setFrameShape(QFrame.Shape.Box)
        self.frame.setFrameShadow(QFrame.Shadow.Raised)
        self.frame.setLineWidth(1)
        self.gridLayout_2 = QGridLayout(self.frame)
        self.gridLayout_2.setSpacing(0)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.gridLayout_2.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel(self.frame)
        self.label.setObjectName(u"label")
        self.label.setMinimumSize(QSize(0, 30))
        self.label.setMaximumSize(QSize(452, 30))
        font = QFont()
        font.setFamilies([u"Segoe UI"])
        font.setPointSize(10)
        font.setBold(False)
        font.setItalic(False)
        self.label.setFont(font)
        self.label.setTextFormat(Qt.TextFormat.AutoText)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_2.addWidget(self.label, 0, 0, 1, 1)


        self.gridLayout_4.addWidget(self.frame, 0, 0, 1, 1)

        self.frame_2 = QFrame(Form)
        self.frame_2.setObjectName(u"frame_2")
        self.frame_2.setMinimumSize(QSize(0, 0))
        self.frame_2.setMaximumSize(QSize(16777215, 460))
        self.frame_2.setFrameShape(QFrame.Shape.Box)
        self.frame_2.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_3 = QGridLayout(self.frame_2)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.gridLayout_3.setHorizontalSpacing(4)
        self.gridLayout_3.setVerticalSpacing(2)
        self.gridLayout_3.setContentsMargins(4, 6, 4, 4)
        self.frame_plot = QFrame(self.frame_2)
        self.frame_plot.setObjectName(u"frame_plot")
        self.frame_plot.setMinimumSize(QSize(0, 48))
        self.frame_plot.setMaximumSize(QSize(16777215, 48))
        self.frame_plot.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_plot.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_47 = QGridLayout(self.frame_plot)
        self.gridLayout_47.setSpacing(2)
        self.gridLayout_47.setObjectName(u"gridLayout_47")
        self.gridLayout_47.setContentsMargins(2, 2, 2, 2)
        self.pushButton_plot_data = QPushButton(self.frame_plot)
        self.pushButton_plot_data.setObjectName(u"pushButton_plot_data")
        self.pushButton_plot_data.setMinimumSize(QSize(100, 32))
        self.pushButton_plot_data.setMaximumSize(QSize(100, 32))
        font1 = QFont()
        font1.setPointSize(10)
        self.pushButton_plot_data.setFont(font1)
        self.pushButton_plot_data.setStyleSheet(u"")
        self.pushButton_plot_data.setFlat(False)

        self.gridLayout_47.addWidget(self.pushButton_plot_data, 0, 0, 1, 1)


        self.gridLayout_3.addWidget(self.frame_plot, 3, 0, 1, 1)

        self.frame_selection_controls = QFrame(self.frame_2)
        self.frame_selection_controls.setObjectName(u"frame_selection_controls")
        self.frame_selection_controls.setMinimumSize(QSize(0, 140))
        self.frame_selection_controls.setMaximumSize(QSize(16777215, 150))
        self.frame_selection_controls.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_selection_controls.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout = QGridLayout(self.frame_selection_controls)
        self.gridLayout.setObjectName(u"gridLayout")
        self.gridLayout.setHorizontalSpacing(6)
        self.gridLayout.setVerticalSpacing(2)
        self.gridLayout.setContentsMargins(2, 2, 2, 2)
        self.label_10 = QLabel(self.frame_selection_controls)
        self.label_10.setObjectName(u"label_10")
        self.label_10.setMinimumSize(QSize(110, 30))
        self.label_10.setMaximumSize(QSize(110, 30))
        font2 = QFont()
        font2.setFamilies([u"MS Shell Dlg 2"])
        font2.setPointSize(10)
        font2.setBold(False)
        font2.setItalic(False)
        self.label_10.setFont(font2)
        self.label_10.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout.addWidget(self.label_10, 0, 1, 1, 1)

        self.comboBox_stress_units = QComboBox(self.frame_selection_controls)
        self.comboBox_stress_units.addItem("")
        self.comboBox_stress_units.addItem("")
        self.comboBox_stress_units.addItem("")
        self.comboBox_stress_units.addItem("")
        self.comboBox_stress_units.addItem("")
        self.comboBox_stress_units.addItem("")
        self.comboBox_stress_units.setObjectName(u"comboBox_stress_units")
        self.comboBox_stress_units.setMinimumSize(QSize(180, 28))
        self.comboBox_stress_units.setMaximumSize(QSize(180, 28))
        self.comboBox_stress_units.setFont(font1)
        self.comboBox_stress_units.setStyleSheet(u"")

        self.gridLayout.addWidget(self.comboBox_stress_units, 3, 2, 1, 1)

        self.lineEdit_selection_id = QLineEdit(self.frame_selection_controls)
        self.lineEdit_selection_id.setObjectName(u"lineEdit_selection_id")
        self.lineEdit_selection_id.setMinimumSize(QSize(180, 28))
        self.lineEdit_selection_id.setMaximumSize(QSize(180, 28))
        self.lineEdit_selection_id.setFont(font1)
        self.lineEdit_selection_id.setStyleSheet(u"")
        self.lineEdit_selection_id.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout.addWidget(self.lineEdit_selection_id, 0, 2, 1, 1)

        self.label_2 = QLabel(self.frame_selection_controls)
        self.label_2.setObjectName(u"label_2")
        self.label_2.setMinimumSize(QSize(110, 30))
        self.label_2.setMaximumSize(QSize(110, 30))
        self.label_2.setFont(font1)
        self.label_2.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout.addWidget(self.label_2, 1, 1, 1, 1)

        self.comboBox_structural_stresses = QComboBox(self.frame_selection_controls)
        self.comboBox_structural_stresses.addItem("")
        self.comboBox_structural_stresses.addItem("")
        self.comboBox_structural_stresses.addItem("")
        self.comboBox_structural_stresses.addItem("")
        self.comboBox_structural_stresses.addItem("")
        self.comboBox_structural_stresses.addItem("")
        self.comboBox_structural_stresses.setObjectName(u"comboBox_structural_stresses")
        self.comboBox_structural_stresses.setMinimumSize(QSize(180, 28))
        self.comboBox_structural_stresses.setMaximumSize(QSize(180, 28))
        self.comboBox_structural_stresses.setFont(font1)
        self.comboBox_structural_stresses.setStyleSheet(u"")

        self.gridLayout.addWidget(self.comboBox_structural_stresses, 2, 2, 1, 1)

        self.label_linear = QLabel(self.frame_selection_controls)
        self.label_linear.setObjectName(u"label_linear")
        self.label_linear.setMinimumSize(QSize(110, 0))
        self.label_linear.setMaximumSize(QSize(110, 16777215))
        font3 = QFont()
        font3.setPointSize(10)
        font3.setBold(False)
        self.label_linear.setFont(font3)
        self.label_linear.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout.addWidget(self.label_linear, 2, 1, 1, 1)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer_2, 0, 4, 1, 1)

        self.label_linear_2 = QLabel(self.frame_selection_controls)
        self.label_linear_2.setObjectName(u"label_linear_2")
        self.label_linear_2.setMinimumSize(QSize(110, 0))
        self.label_linear_2.setMaximumSize(QSize(110, 16777215))
        self.label_linear_2.setFont(font3)
        self.label_linear_2.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout.addWidget(self.label_linear_2, 3, 1, 1, 1)

        self.comboBox_selector_filter = QComboBox(self.frame_selection_controls)
        self.comboBox_selector_filter.addItem("")
        self.comboBox_selector_filter.addItem("")
        self.comboBox_selector_filter.addItem("")
        self.comboBox_selector_filter.addItem("")
        self.comboBox_selector_filter.setObjectName(u"comboBox_selector_filter")
        self.comboBox_selector_filter.setMinimumSize(QSize(180, 28))
        self.comboBox_selector_filter.setMaximumSize(QSize(180, 28))
        self.comboBox_selector_filter.setFont(font1)
        self.comboBox_selector_filter.setStyleSheet(u"")

        self.gridLayout.addWidget(self.comboBox_selector_filter, 1, 2, 1, 1)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer, 0, 0, 1, 1)

        self.pushButton_clear_results = QPushButton(self.frame_selection_controls)
        self.pushButton_clear_results.setObjectName(u"pushButton_clear_results")
        self.pushButton_clear_results.setMinimumSize(QSize(40, 30))
        self.pushButton_clear_results.setMaximumSize(QSize(40, 30))
        font4 = QFont()
        font4.setFamilies([u"MS Shell Dlg 2"])
        font4.setPointSize(11)
        font4.setBold(True)
        font4.setItalic(False)
        self.pushButton_clear_results.setFont(font4)
        self.pushButton_clear_results.setStyleSheet(u"")
        icon = Icon(u":/icons/reset_icon.png")
        self.pushButton_clear_results.setIcon(icon)
        self.pushButton_clear_results.setIconSize(QSize(20, 20))
        self.pushButton_clear_results.setFlat(False)

        self.gridLayout.addWidget(self.pushButton_clear_results, 0, 3, 1, 1)


        self.gridLayout_3.addWidget(self.frame_selection_controls, 1, 0, 1, 1)

        self.frame_5 = QFrame(self.frame_2)
        self.frame_5.setObjectName(u"frame_5")
        self.frame_5.setMinimumSize(QSize(0, 48))
        self.frame_5.setMaximumSize(QSize(16777215, 48))
        self.frame_5.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_5.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_48 = QGridLayout(self.frame_5)
        self.gridLayout_48.setSpacing(2)
        self.gridLayout_48.setObjectName(u"gridLayout_48")
        self.gridLayout_48.setContentsMargins(2, 2, 2, 2)
        self.pushButton_process_nodal_stresses = QPushButton(self.frame_5)
        self.pushButton_process_nodal_stresses.setObjectName(u"pushButton_process_nodal_stresses")
        self.pushButton_process_nodal_stresses.setMinimumSize(QSize(160, 32))
        self.pushButton_process_nodal_stresses.setMaximumSize(QSize(180, 32))
        self.pushButton_process_nodal_stresses.setFont(font1)
        self.pushButton_process_nodal_stresses.setStyleSheet(u"")
        self.pushButton_process_nodal_stresses.setFlat(False)

        self.gridLayout_48.addWidget(self.pushButton_process_nodal_stresses, 0, 0, 1, 1)


        self.gridLayout_3.addWidget(self.frame_5, 0, 0, 1, 1)

        self.treeWidget_structural_results = QTreeWidget(self.frame_2)
        __qtreewidgetitem = QTreeWidgetItem()
        __qtreewidgetitem.setTextAlignment(3, Qt.AlignCenter);
        __qtreewidgetitem.setTextAlignment(2, Qt.AlignCenter);
        __qtreewidgetitem.setTextAlignment(1, Qt.AlignCenter);
        __qtreewidgetitem.setTextAlignment(0, Qt.AlignCenter);
        self.treeWidget_structural_results.setHeaderItem(__qtreewidgetitem)
        self.treeWidget_structural_results.setObjectName(u"treeWidget_structural_results")
        self.treeWidget_structural_results.setMinimumSize(QSize(320, 100))
        self.treeWidget_structural_results.setMaximumSize(QSize(16777215, 200))
        font5 = QFont()
        font5.setFamilies([u"MS Shell Dlg 2"])
        font5.setPointSize(10)
        font5.setItalic(False)
        self.treeWidget_structural_results.setFont(font5)
        self.treeWidget_structural_results.setIndentation(1)
        self.treeWidget_structural_results.setHeaderHidden(False)
        self.treeWidget_structural_results.header().setHighlightSections(False)
        self.treeWidget_structural_results.header().setProperty(u"showSortIndicator", False)
        self.treeWidget_structural_results.header().setStretchLastSection(True)

        self.gridLayout_3.addWidget(self.treeWidget_structural_results, 2, 0, 1, 1)


        self.gridLayout_4.addWidget(self.frame_2, 1, 0, 1, 1)


        self.retranslateUi(Form)

        self.comboBox_stress_units.setCurrentIndex(0)
        self.comboBox_structural_stresses.setCurrentIndex(0)
        self.comboBox_selector_filter.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(Form)
    # setupUi

    def retranslateUi(self, Form):
        Form.setWindowTitle(QCoreApplication.translate("Form", u"Form", None))
        self.label.setText(QCoreApplication.translate("Form", u"Stress plot (static)", None))
        self.pushButton_plot_data.setText(QCoreApplication.translate("Form", u"Plot data", None))
        self.label_10.setText(QCoreApplication.translate("Form", u"Selected ID: ", None))
        self.comboBox_stress_units.setItemText(0, QCoreApplication.translate("Form", u"MPa", None))
        self.comboBox_stress_units.setItemText(1, QCoreApplication.translate("Form", u"kPa", None))
        self.comboBox_stress_units.setItemText(2, QCoreApplication.translate("Form", u"Pa", None))
        self.comboBox_stress_units.setItemText(3, QCoreApplication.translate("Form", u"ksi", None))
        self.comboBox_stress_units.setItemText(4, QCoreApplication.translate("Form", u"psi", None))
        self.comboBox_stress_units.setItemText(5, QCoreApplication.translate("Form", u"N/m\u00b2", None))

        self.lineEdit_selection_id.setText("")
        self.label_2.setText(QCoreApplication.translate("Form", u"Selector filter: ", None))
        self.comboBox_structural_stresses.setItemText(0, QCoreApplication.translate("Form", u"Normal stress x", None))
        self.comboBox_structural_stresses.setItemText(1, QCoreApplication.translate("Form", u"Normal stress y", None))
        self.comboBox_structural_stresses.setItemText(2, QCoreApplication.translate("Form", u"Normal stress z", None))
        self.comboBox_structural_stresses.setItemText(3, QCoreApplication.translate("Form", u"Shear stress xy", None))
        self.comboBox_structural_stresses.setItemText(4, QCoreApplication.translate("Form", u"Shear stress xz", None))
        self.comboBox_structural_stresses.setItemText(5, QCoreApplication.translate("Form", u"Shear stress yz", None))

        self.label_linear.setText(QCoreApplication.translate("Form", u"Plotting results:", None))
        self.label_linear_2.setText(QCoreApplication.translate("Form", u"Stress units:", None))
        self.comboBox_selector_filter.setItemText(0, QCoreApplication.translate("Form", u"Surfaces", None))
        self.comboBox_selector_filter.setItemText(1, QCoreApplication.translate("Form", u"Line", None))
        self.comboBox_selector_filter.setItemText(2, QCoreApplication.translate("Form", u"Points", None))
        self.comboBox_selector_filter.setItemText(3, QCoreApplication.translate("Form", u"Nodes", None))

#if QT_CONFIG(tooltip)
        self.pushButton_clear_results.setToolTip(QCoreApplication.translate("Form", u"<html><head/><body><p><span style=\" font-size:10pt; font-weight:400;\">Press to export the current response function</span></p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.pushButton_clear_results.setText("")
        self.pushButton_process_nodal_stresses.setText(QCoreApplication.translate("Form", u"Process nodal stresses", None))
        ___qtreewidgetitem = self.treeWidget_structural_results.headerItem()
        ___qtreewidgetitem.setText(3, QCoreApplication.translate("Form", u"Unit", None));
        ___qtreewidgetitem.setText(2, QCoreApplication.translate("Form", u"Results", None));
        ___qtreewidgetitem.setText(1, QCoreApplication.translate("Form", u"ID", None));
        ___qtreewidgetitem.setText(0, QCoreApplication.translate("Form", u"Entity", None));
    # retranslateUi



class StructuralStress2dPlotStaticInputs_UI(QWidget, Ui_Form):
    """
    Component Hierarchy:
    - Form: QWidget
        - (Layout): QGridLayout
                - frame: QFrame
                    - (Layout): QGridLayout
                            - label: QLabel
                - frame_2: QFrame
                    - (Layout): QGridLayout
                            - frame_plot: QFrame
                                - (Layout): QGridLayout
                                        - pushButton_plot_data: QPushButton
                            - frame_selection_controls: QFrame
                                - (Layout): QGridLayout
                                        - label_10: QLabel
                                        - comboBox_stress_units: QComboBox
                                        - lineEdit_selection_id: QLineEdit
                                        - label_2: QLabel
                                        - comboBox_structural_stresses: QComboBox
                                        - label_linear: QLabel
                                        - label_linear_2: QLabel
                                        - comboBox_selector_filter: QComboBox
                                        - pushButton_clear_results: QPushButton
                            - frame_5: QFrame
                                - (Layout): QGridLayout
                                        - pushButton_process_nodal_stresses: QPushButton
                            - treeWidget_structural_results: QTreeWidget
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setupUi(self)
