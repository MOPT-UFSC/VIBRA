# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'particle_velocity_inputs.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFrame,
    QGridLayout, QLabel, QLineEdit, QPushButton,
    QSizePolicy, QSpacerItem, QWidget)

from vibra.interface.formatters.icons import Icon

class Ui_Form(object):
    def setupUi(self, Form):
        if not Form.objectName():
            Form.setObjectName(u"Form")
        Form.resize(465, 398)
        Form.setMinimumSize(QSize(0, 360))
        Form.setMaximumSize(QSize(16777215, 16777215))
        self.gridLayout_4 = QGridLayout(Form)
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.gridLayout_4.setHorizontalSpacing(0)
        self.gridLayout_4.setVerticalSpacing(4)
        self.gridLayout_4.setContentsMargins(0, 2, 0, 2)
        self.frame_2 = QFrame(Form)
        self.frame_2.setObjectName(u"frame_2")
        self.frame_2.setMinimumSize(QSize(0, 0))
        self.frame_2.setMaximumSize(QSize(16777215, 460))
        self.frame_2.setFrameShape(QFrame.Shape.Box)
        self.frame_2.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_3 = QGridLayout(self.frame_2)
        self.gridLayout_3.setSpacing(4)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.gridLayout_3.setContentsMargins(4, 4, 4, 4)
        self.frame_convert_data = QFrame(self.frame_2)
        self.frame_convert_data.setObjectName(u"frame_convert_data")
        self.frame_convert_data.setMinimumSize(QSize(0, 40))
        self.frame_convert_data.setMaximumSize(QSize(16777215, 40))
        self.frame_convert_data.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_convert_data.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_10 = QGridLayout(self.frame_convert_data)
        self.gridLayout_10.setObjectName(u"gridLayout_10")
        self.gridLayout_10.setHorizontalSpacing(6)
        self.gridLayout_10.setVerticalSpacing(2)
        self.gridLayout_10.setContentsMargins(2, 2, 2, 2)
        self.horizontalSpacer_11 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_10.addItem(self.horizontalSpacer_11, 0, 0, 1, 1)

        self.horizontalSpacer_12 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_10.addItem(self.horizontalSpacer_12, 0, 3, 1, 1)

        self.checkBox_convert_to_volume_velocity = QCheckBox(self.frame_convert_data)
        self.checkBox_convert_to_volume_velocity.setObjectName(u"checkBox_convert_to_volume_velocity")
        self.checkBox_convert_to_volume_velocity.setMinimumSize(QSize(200, 0))
        font = QFont()
        font.setPointSize(10)
        self.checkBox_convert_to_volume_velocity.setFont(font)

        self.gridLayout_10.addWidget(self.checkBox_convert_to_volume_velocity, 0, 2, 1, 1)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_10.addItem(self.horizontalSpacer, 0, 1, 1, 1)


        self.gridLayout_3.addWidget(self.frame_convert_data, 2, 0, 1, 1)

        self.frame_3 = QFrame(self.frame_2)
        self.frame_3.setObjectName(u"frame_3")
        self.frame_3.setMinimumSize(QSize(0, 48))
        self.frame_3.setMaximumSize(QSize(16777215, 48))
        self.frame_3.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_3.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_47 = QGridLayout(self.frame_3)
        self.gridLayout_47.setSpacing(2)
        self.gridLayout_47.setObjectName(u"gridLayout_47")
        self.gridLayout_47.setContentsMargins(2, 2, 2, 2)
        self.pushButton_plot_data = QPushButton(self.frame_3)
        self.pushButton_plot_data.setObjectName(u"pushButton_plot_data")
        self.pushButton_plot_data.setMinimumSize(QSize(120, 32))
        self.pushButton_plot_data.setMaximumSize(QSize(120, 32))
        self.pushButton_plot_data.setFont(font)
        self.pushButton_plot_data.setStyleSheet(u"")
        self.pushButton_plot_data.setFlat(False)

        self.gridLayout_47.addWidget(self.pushButton_plot_data, 0, 0, 1, 1)


        self.gridLayout_3.addWidget(self.frame_3, 3, 0, 1, 1)

        self.frame_5 = QFrame(self.frame_2)
        self.frame_5.setObjectName(u"frame_5")
        self.frame_5.setMinimumSize(QSize(0, 48))
        self.frame_5.setMaximumSize(QSize(16777215, 200))
        self.frame_5.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_5.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_6 = QGridLayout(self.frame_5)
        self.gridLayout_6.setSpacing(6)
        self.gridLayout_6.setObjectName(u"gridLayout_6")
        self.gridLayout_6.setContentsMargins(2, 6, 2, 2)
        self.label_10 = QLabel(self.frame_5)
        self.label_10.setObjectName(u"label_10")
        self.label_10.setMinimumSize(QSize(110, 30))
        self.label_10.setMaximumSize(QSize(110, 30))
        font1 = QFont()
        font1.setFamilies([u"MS Shell Dlg 2"])
        font1.setPointSize(10)
        font1.setBold(False)
        font1.setItalic(False)
        self.label_10.setFont(font1)
        self.label_10.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_10, 1, 1, 1, 1)

        self.comboBox_nodal_normals = QComboBox(self.frame_5)
        self.comboBox_nodal_normals.addItem("")
        self.comboBox_nodal_normals.addItem("")
        self.comboBox_nodal_normals.setObjectName(u"comboBox_nodal_normals")
        self.comboBox_nodal_normals.setMinimumSize(QSize(140, 30))
        self.comboBox_nodal_normals.setMaximumSize(QSize(140, 30))
        self.comboBox_nodal_normals.setFont(font)
        self.comboBox_nodal_normals.setStyleSheet(u"")

        self.gridLayout_6.addWidget(self.comboBox_nodal_normals, 3, 2, 1, 1)

        self.label_2 = QLabel(self.frame_5)
        self.label_2.setObjectName(u"label_2")
        self.label_2.setMinimumSize(QSize(110, 30))
        self.label_2.setMaximumSize(QSize(110, 30))
        self.label_2.setFont(font)
        self.label_2.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_2, 0, 1, 1, 1)

        self.frame_6 = QFrame(self.frame_5)
        self.frame_6.setObjectName(u"frame_6")
        self.frame_6.setMinimumSize(QSize(40, 30))
        self.frame_6.setMaximumSize(QSize(40, 30))
        self.frame_6.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_6.setFrameShadow(QFrame.Shadow.Raised)

        self.gridLayout_6.addWidget(self.frame_6, 0, 3, 1, 1)

        self.label_3 = QLabel(self.frame_5)
        self.label_3.setObjectName(u"label_3")
        self.label_3.setMinimumSize(QSize(110, 30))
        self.label_3.setMaximumSize(QSize(110, 30))
        self.label_3.setFont(font)
        self.label_3.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_3, 2, 1, 1, 1)

        self.pushButton_export_data = QPushButton(self.frame_5)
        self.pushButton_export_data.setObjectName(u"pushButton_export_data")
        self.pushButton_export_data.setMinimumSize(QSize(40, 30))
        self.pushButton_export_data.setMaximumSize(QSize(40, 30))
        font2 = QFont()
        font2.setFamilies([u"MS Shell Dlg 2"])
        font2.setPointSize(11)
        font2.setBold(True)
        font2.setItalic(False)
        self.pushButton_export_data.setFont(font2)
        self.pushButton_export_data.setStyleSheet(u"")
        icon = Icon(u":/icons/save_as.png")
        self.pushButton_export_data.setIcon(icon)
        self.pushButton_export_data.setIconSize(QSize(20, 20))
        self.pushButton_export_data.setFlat(False)

        self.gridLayout_6.addWidget(self.pushButton_export_data, 1, 3, 1, 1)

        self.label_5 = QLabel(self.frame_5)
        self.label_5.setObjectName(u"label_5")
        self.label_5.setMinimumSize(QSize(110, 30))
        self.label_5.setMaximumSize(QSize(110, 30))
        self.label_5.setFont(font)
        self.label_5.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_5, 3, 1, 1, 1)

        self.comboBox_selector_filter = QComboBox(self.frame_5)
        self.comboBox_selector_filter.addItem("")
        self.comboBox_selector_filter.addItem("")
        self.comboBox_selector_filter.setObjectName(u"comboBox_selector_filter")
        self.comboBox_selector_filter.setMinimumSize(QSize(140, 30))
        self.comboBox_selector_filter.setMaximumSize(QSize(140, 30))
        self.comboBox_selector_filter.setFont(font)
        self.comboBox_selector_filter.setStyleSheet(u"")

        self.gridLayout_6.addWidget(self.comboBox_selector_filter, 0, 2, 1, 1)

        self.horizontalSpacer_3 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_6.addItem(self.horizontalSpacer_3, 0, 0, 1, 1)

        self.comboBox_volumes = QComboBox(self.frame_5)
        self.comboBox_volumes.setObjectName(u"comboBox_volumes")
        self.comboBox_volumes.setMinimumSize(QSize(140, 30))
        self.comboBox_volumes.setMaximumSize(QSize(140, 30))
        self.comboBox_volumes.setFont(font)
        self.comboBox_volumes.setStyleSheet(u"")

        self.gridLayout_6.addWidget(self.comboBox_volumes, 2, 2, 1, 1)

        self.lineEdit_selection_id = QLineEdit(self.frame_5)
        self.lineEdit_selection_id.setObjectName(u"lineEdit_selection_id")
        self.lineEdit_selection_id.setMinimumSize(QSize(140, 30))
        self.lineEdit_selection_id.setMaximumSize(QSize(140, 30))
        self.lineEdit_selection_id.setFont(font)
        self.lineEdit_selection_id.setStyleSheet(u"")
        self.lineEdit_selection_id.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_6.addWidget(self.lineEdit_selection_id, 1, 2, 1, 1)

        self.horizontalSpacer_4 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_6.addItem(self.horizontalSpacer_4, 0, 4, 1, 1)

        self.comboBox_component_selector = QComboBox(self.frame_5)
        self.comboBox_component_selector.addItem("")
        self.comboBox_component_selector.addItem("")
        self.comboBox_component_selector.addItem("")
        self.comboBox_component_selector.addItem("")
        self.comboBox_component_selector.setObjectName(u"comboBox_component_selector")
        self.comboBox_component_selector.setMinimumSize(QSize(140, 30))
        self.comboBox_component_selector.setMaximumSize(QSize(140, 30))
        self.comboBox_component_selector.setFont(font)
        self.comboBox_component_selector.setStyleSheet(u"")

        self.gridLayout_6.addWidget(self.comboBox_component_selector, 4, 2, 1, 1)

        self.label_4 = QLabel(self.frame_5)
        self.label_4.setObjectName(u"label_4")
        self.label_4.setMinimumSize(QSize(110, 30))
        self.label_4.setMaximumSize(QSize(110, 30))
        self.label_4.setFont(font)
        self.label_4.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_4, 4, 1, 1, 1)


        self.gridLayout_3.addWidget(self.frame_5, 0, 0, 2, 1)


        self.gridLayout_4.addWidget(self.frame_2, 1, 0, 1, 1)

        self.frame = QFrame(Form)
        self.frame.setObjectName(u"frame")
        self.frame.setMinimumSize(QSize(0, 40))
        self.frame.setMaximumSize(QSize(16777215, 40))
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
        self.label.setFont(font1)
        self.label.setTextFormat(Qt.TextFormat.AutoText)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_2.addWidget(self.label, 0, 0, 1, 1)


        self.gridLayout_4.addWidget(self.frame, 0, 0, 1, 1)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_4.addItem(self.verticalSpacer, 2, 0, 1, 1)


        self.retranslateUi(Form)

        self.comboBox_nodal_normals.setCurrentIndex(0)
        self.comboBox_selector_filter.setCurrentIndex(0)
        self.comboBox_volumes.setCurrentIndex(-1)
        self.comboBox_component_selector.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(Form)
    # setupUi

    def retranslateUi(self, Form):
        Form.setWindowTitle(QCoreApplication.translate("Form", u"Plot particle velocity", None))
        self.checkBox_convert_to_volume_velocity.setText(QCoreApplication.translate("Form", u"Convert to volume velocity", None))
        self.pushButton_plot_data.setText(QCoreApplication.translate("Form", u"Plot data", None))
        self.label_10.setText(QCoreApplication.translate("Form", u"Selected ID: ", None))
        self.comboBox_nodal_normals.setItemText(0, QCoreApplication.translate("Form", u"Hide", None))
        self.comboBox_nodal_normals.setItemText(1, QCoreApplication.translate("Form", u"Show", None))

        self.label_2.setText(QCoreApplication.translate("Form", u"Selector filter: ", None))
        self.label_3.setText(QCoreApplication.translate("Form", u"Volume ID: ", None))
#if QT_CONFIG(tooltip)
        self.pushButton_export_data.setToolTip(QCoreApplication.translate("Form", u"<html><head/><body><p><span style=\" font-size:10pt; font-weight:400;\">Press to export the current response function</span></p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.pushButton_export_data.setText("")
        self.label_5.setText(QCoreApplication.translate("Form", u"Nodal normals: ", None))
        self.comboBox_selector_filter.setItemText(0, QCoreApplication.translate("Form", u"Surfaces", None))
        self.comboBox_selector_filter.setItemText(1, QCoreApplication.translate("Form", u"Nodes", None))

        self.lineEdit_selection_id.setText("")
        self.comboBox_component_selector.setItemText(0, QCoreApplication.translate("Form", u"x-axis", None))
        self.comboBox_component_selector.setItemText(1, QCoreApplication.translate("Form", u"y-axis", None))
        self.comboBox_component_selector.setItemText(2, QCoreApplication.translate("Form", u" z-axis", None))
        self.comboBox_component_selector.setItemText(3, QCoreApplication.translate("Form", u"normal", None))

        self.label_4.setText(QCoreApplication.translate("Form", u"Component: ", None))
        self.label.setText(QCoreApplication.translate("Form", u"Plot particle velocity frequency response", None))
    # retranslateUi



class ParticleVelocityInputs_UI(QWidget, Ui_Form):
    """
    Component Hierarchy:
    - Form: QWidget
        - (Layout): QGridLayout
                - frame_2: QFrame
                    - (Layout): QGridLayout
                            - frame_convert_data: QFrame
                                - (Layout): QGridLayout
                                        - checkBox_convert_to_volume_velocity: QCheckBox
                            - frame_3: QFrame
                                - (Layout): QGridLayout
                                        - pushButton_plot_data: QPushButton
                            - frame_5: QFrame
                                - (Layout): QGridLayout
                                        - label_10: QLabel
                                        - comboBox_nodal_normals: QComboBox
                                        - label_2: QLabel
                                        - frame_6: QFrame
                                        - label_3: QLabel
                                        - pushButton_export_data: QPushButton
                                        - label_5: QLabel
                                        - comboBox_selector_filter: QComboBox
                                        - comboBox_volumes: QComboBox
                                        - lineEdit_selection_id: QLineEdit
                                        - comboBox_component_selector: QComboBox
                                        - label_4: QLabel
                - frame: QFrame
                    - (Layout): QGridLayout
                            - label: QLabel
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setupUi(self)
