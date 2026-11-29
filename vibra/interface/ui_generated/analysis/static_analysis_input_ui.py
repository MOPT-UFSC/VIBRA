# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'static_analysis_input.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QFrame,
    QGridLayout, QLabel, QLineEdit, QPushButton,
    QSizePolicy, QSpacerItem, QWidget)

from vibra.interface.formatters.icons import Icon

class Ui_Dialog(object):
    def setupUi(self, Dialog):
        if not Dialog.objectName():
            Dialog.setObjectName(u"Dialog")
        Dialog.setWindowModality(Qt.WindowModality.NonModal)
        Dialog.resize(405, 336)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(Dialog.sizePolicy().hasHeightForWidth())
        Dialog.setSizePolicy(sizePolicy)
        Dialog.setMinimumSize(QSize(320, 280))
        Dialog.setMaximumSize(QSize(600, 600))
        Dialog.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)
        icon = Icon(u"../../../../../../OpenPulse/Downloads/load - Copia.png")
        Dialog.setWindowIcon(icon)
        self.gridLayout = QGridLayout(Dialog)
        self.gridLayout.setSpacing(4)
        self.gridLayout.setObjectName(u"gridLayout")
        self.gridLayout.setContentsMargins(4, 4, 4, 4)
        self.frame_title = QFrame(Dialog)
        self.frame_title.setObjectName(u"frame_title")
        self.frame_title.setMaximumSize(QSize(16777215, 48))
        font = QFont()
        font.setFamilies([u"Arial"])
        font.setPointSize(12)
        font.setBold(True)
        self.frame_title.setFont(font)
        self.frame_title.setStyleSheet(u"")
        self.frame_title.setFrameShape(QFrame.Shape.Box)
        self.frame_title.setFrameShadow(QFrame.Shadow.Raised)
        self.frame_title.setLineWidth(1)
        self.gridLayout_2 = QGridLayout(self.frame_title)
        self.gridLayout_2.setSpacing(0)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.gridLayout_2.setContentsMargins(0, 0, 0, 0)
        self.label_title = QLabel(self.frame_title)
        self.label_title.setObjectName(u"label_title")
        self.label_title.setMinimumSize(QSize(0, 32))
        self.label_title.setMaximumSize(QSize(16777215, 32))
        font1 = QFont()
        font1.setFamilies([u"MS Shell Dlg 2"])
        font1.setPointSize(11)
        font1.setBold(False)
        font1.setItalic(False)
        font1.setKerning(False)
        self.label_title.setFont(font1)
        self.label_title.setTextFormat(Qt.TextFormat.AutoText)
        self.label_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_2.addWidget(self.label_title, 0, 0, 1, 1)


        self.gridLayout.addWidget(self.frame_title, 0, 0, 1, 1)

        self.frame_button = QFrame(Dialog)
        self.frame_button.setObjectName(u"frame_button")
        self.frame_button.setMinimumSize(QSize(0, 48))
        self.frame_button.setMaximumSize(QSize(16777215, 48))
        self.frame_button.setFont(font)
        self.frame_button.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_button.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_3 = QGridLayout(self.frame_button)
        self.gridLayout_3.setSpacing(2)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.gridLayout_3.setContentsMargins(2, 2, 2, 2)
        self.pushButton_enter_setup = QPushButton(self.frame_button)
        self.pushButton_enter_setup.setObjectName(u"pushButton_enter_setup")
        self.pushButton_enter_setup.setMinimumSize(QSize(100, 28))
        self.pushButton_enter_setup.setMaximumSize(QSize(100, 28))
        font2 = QFont()
        font2.setFamilies([u"MS Shell Dlg 2"])
        font2.setPointSize(10)
        font2.setBold(False)
        font2.setItalic(False)
        self.pushButton_enter_setup.setFont(font2)
        self.pushButton_enter_setup.setStyleSheet(u"")

        self.gridLayout_3.addWidget(self.pushButton_enter_setup, 0, 0, 1, 1)

        self.pushButton_run_analysis = QPushButton(self.frame_button)
        self.pushButton_run_analysis.setObjectName(u"pushButton_run_analysis")
        self.pushButton_run_analysis.setMinimumSize(QSize(100, 28))
        self.pushButton_run_analysis.setMaximumSize(QSize(100, 28))
        font3 = QFont()
        font3.setFamilies([u"MS Shell Dlg 2"])
        font3.setPointSize(10)
        font3.setBold(False)
        self.pushButton_run_analysis.setFont(font3)
        self.pushButton_run_analysis.setStyleSheet(u"")
        self.pushButton_run_analysis.setAutoDefault(False)

        self.gridLayout_3.addWidget(self.pushButton_run_analysis, 0, 1, 1, 1)


        self.gridLayout.addWidget(self.frame_button, 2, 0, 1, 1)

        self.frame = QFrame(Dialog)
        self.frame.setObjectName(u"frame")
        self.frame.setMinimumSize(QSize(0, 150))
        self.frame.setFrameShape(QFrame.Shape.Box)
        self.frame.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_8 = QGridLayout(self.frame)
        self.gridLayout_8.setSpacing(2)
        self.gridLayout_8.setObjectName(u"gridLayout_8")
        self.gridLayout_8.setContentsMargins(2, 2, 2, 2)
        self.frame_x_direction = QFrame(self.frame)
        self.frame_x_direction.setObjectName(u"frame_x_direction")
        self.frame_x_direction.setMinimumSize(QSize(0, 40))
        self.frame_x_direction.setMaximumSize(QSize(16777215, 16777215))
        self.frame_x_direction.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_x_direction.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_6 = QGridLayout(self.frame_x_direction)
        self.gridLayout_6.setObjectName(u"gridLayout_6")
        self.gridLayout_6.setHorizontalSpacing(6)
        self.gridLayout_6.setVerticalSpacing(2)
        self.gridLayout_6.setContentsMargins(2, 0, 2, 0)
        self.lineEdit_acceleration_x_axis = QLineEdit(self.frame_x_direction)
        self.lineEdit_acceleration_x_axis.setObjectName(u"lineEdit_acceleration_x_axis")
        self.lineEdit_acceleration_x_axis.setMinimumSize(QSize(90, 28))
        self.lineEdit_acceleration_x_axis.setMaximumSize(QSize(140, 28))
        self.lineEdit_acceleration_x_axis.setFont(font2)
        self.lineEdit_acceleration_x_axis.setStyleSheet(u"")
        self.lineEdit_acceleration_x_axis.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_6.addWidget(self.lineEdit_acceleration_x_axis, 3, 2, 1, 1)

        self.label_acc_unit_z = QLabel(self.frame_x_direction)
        self.label_acc_unit_z.setObjectName(u"label_acc_unit_z")
        self.label_acc_unit_z.setMinimumSize(QSize(60, 28))
        self.label_acc_unit_z.setMaximumSize(QSize(60, 28))
        font4 = QFont()
        font4.setPointSize(10)
        font4.setBold(False)
        font4.setItalic(False)
        self.label_acc_unit_z.setFont(font4)
        self.label_acc_unit_z.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_acc_unit_z, 5, 3, 1, 1)

        self.label_acc_unit_y = QLabel(self.frame_x_direction)
        self.label_acc_unit_y.setObjectName(u"label_acc_unit_y")
        self.label_acc_unit_y.setMinimumSize(QSize(60, 28))
        self.label_acc_unit_y.setMaximumSize(QSize(60, 28))
        self.label_acc_unit_y.setFont(font4)
        self.label_acc_unit_y.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_acc_unit_y, 4, 3, 1, 1)

        self.label_acc_z = QLabel(self.frame_x_direction)
        self.label_acc_z.setObjectName(u"label_acc_z")
        self.label_acc_z.setMinimumSize(QSize(0, 28))
        self.label_acc_z.setMaximumSize(QSize(16777215, 28))
        font5 = QFont()
        font5.setPointSize(10)
        font5.setBold(False)
        self.label_acc_z.setFont(font5)
        self.label_acc_z.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_acc_z, 5, 1, 1, 1)

        self.checkBox_self_weight_load = QCheckBox(self.frame_x_direction)
        self.checkBox_self_weight_load.setObjectName(u"checkBox_self_weight_load")
        self.checkBox_self_weight_load.setMinimumSize(QSize(0, 26))
        self.checkBox_self_weight_load.setMaximumSize(QSize(180, 26))
        font6 = QFont()
        font6.setPointSize(10)
        font6.setBold(False)
        font6.setKerning(False)
        self.checkBox_self_weight_load.setFont(font6)
        self.checkBox_self_weight_load.setChecked(True)

        self.gridLayout_6.addWidget(self.checkBox_self_weight_load, 1, 2, 1, 1)

        self.horizontalSpacer_4 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_6.addItem(self.horizontalSpacer_4, 3, 4, 1, 1)

        self.label_acc_y = QLabel(self.frame_x_direction)
        self.label_acc_y.setObjectName(u"label_acc_y")
        self.label_acc_y.setMinimumSize(QSize(0, 28))
        self.label_acc_y.setMaximumSize(QSize(16777215, 28))
        self.label_acc_y.setFont(font5)
        self.label_acc_y.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_acc_y, 4, 1, 1, 1)

        self.lineEdit_acceleration_z_axis = QLineEdit(self.frame_x_direction)
        self.lineEdit_acceleration_z_axis.setObjectName(u"lineEdit_acceleration_z_axis")
        self.lineEdit_acceleration_z_axis.setMinimumSize(QSize(90, 28))
        self.lineEdit_acceleration_z_axis.setMaximumSize(QSize(140, 28))
        self.lineEdit_acceleration_z_axis.setFont(font2)
        self.lineEdit_acceleration_z_axis.setStyleSheet(u"")
        self.lineEdit_acceleration_z_axis.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_6.addWidget(self.lineEdit_acceleration_z_axis, 5, 2, 1, 1)

        self.lineEdit_acceleration_y_axis = QLineEdit(self.frame_x_direction)
        self.lineEdit_acceleration_y_axis.setObjectName(u"lineEdit_acceleration_y_axis")
        self.lineEdit_acceleration_y_axis.setMinimumSize(QSize(90, 28))
        self.lineEdit_acceleration_y_axis.setMaximumSize(QSize(140, 28))
        self.lineEdit_acceleration_y_axis.setFont(font2)
        self.lineEdit_acceleration_y_axis.setStyleSheet(u"")
        self.lineEdit_acceleration_y_axis.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_6.addWidget(self.lineEdit_acceleration_y_axis, 4, 2, 1, 1)

        self.horizontalSpacer_3 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_6.addItem(self.horizontalSpacer_3, 3, 0, 1, 1)

        self.label_acc_x = QLabel(self.frame_x_direction)
        self.label_acc_x.setObjectName(u"label_acc_x")
        self.label_acc_x.setMinimumSize(QSize(0, 28))
        self.label_acc_x.setMaximumSize(QSize(16777215, 28))
        self.label_acc_x.setFont(font5)
        self.label_acc_x.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_acc_x, 3, 1, 1, 1)

        self.label_acc_unit_x = QLabel(self.frame_x_direction)
        self.label_acc_unit_x.setObjectName(u"label_acc_unit_x")
        self.label_acc_unit_x.setMinimumSize(QSize(60, 28))
        self.label_acc_unit_x.setMaximumSize(QSize(60, 28))
        self.label_acc_unit_x.setFont(font4)
        self.label_acc_unit_x.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_6.addWidget(self.label_acc_unit_x, 3, 3, 1, 1)

        self.checkBox_external_loads = QCheckBox(self.frame_x_direction)
        self.checkBox_external_loads.setObjectName(u"checkBox_external_loads")
        self.checkBox_external_loads.setMinimumSize(QSize(0, 26))
        self.checkBox_external_loads.setMaximumSize(QSize(180, 26))
        self.checkBox_external_loads.setFont(font6)
        self.checkBox_external_loads.setChecked(True)

        self.gridLayout_6.addWidget(self.checkBox_external_loads, 0, 2, 1, 1)


        self.gridLayout_8.addWidget(self.frame_x_direction, 1, 0, 1, 1)


        self.gridLayout.addWidget(self.frame, 1, 0, 1, 1)


        self.retranslateUi(Dialog)

        self.pushButton_run_analysis.setDefault(True)


        QMetaObject.connectSlotsByName(Dialog)
    # setupUi

    def retranslateUi(self, Dialog):
        Dialog.setWindowTitle(QCoreApplication.translate("Dialog", u"Static Analysis Setup", None))
#if QT_CONFIG(whatsthis)
        Dialog.setWhatsThis("")
#endif // QT_CONFIG(whatsthis)
        self.label_title.setText(QCoreApplication.translate("Dialog", u"Static analysis setup", None))
        self.pushButton_enter_setup.setText(QCoreApplication.translate("Dialog", u"Enter setup", None))
        self.pushButton_run_analysis.setText(QCoreApplication.translate("Dialog", u"Run Analysis", None))
        self.lineEdit_acceleration_x_axis.setText("")
        self.label_acc_unit_z.setText(QCoreApplication.translate("Dialog", u"[m/s\u00b2]", None))
        self.label_acc_unit_y.setText(QCoreApplication.translate("Dialog", u"[m/s\u00b2]", None))
        self.label_acc_z.setText(QCoreApplication.translate("Dialog", u"z-axis acceleration:", None))
        self.checkBox_self_weight_load.setText(QCoreApplication.translate("Dialog", u"Self weight load", None))
        self.label_acc_y.setText(QCoreApplication.translate("Dialog", u"y-axis acceleration:", None))
        self.lineEdit_acceleration_y_axis.setText(QCoreApplication.translate("Dialog", u"-9.80665", None))
        self.label_acc_x.setText(QCoreApplication.translate("Dialog", u"x-axis acceleration:", None))
        self.label_acc_unit_x.setText(QCoreApplication.translate("Dialog", u"[m/s\u00b2]", None))
        self.checkBox_external_loads.setText(QCoreApplication.translate("Dialog", u"External loads", None))
    # retranslateUi



class StaticAnalysisInput_UI(QDialog, Ui_Dialog):
    """
    Component Hierarchy:
    - Dialog: QDialog
        - (Layout): QGridLayout
                - frame_title: QFrame
                    - (Layout): QGridLayout
                            - label_title: QLabel
                - frame_button: QFrame
                    - (Layout): QGridLayout
                            - pushButton_enter_setup: QPushButton
                            - pushButton_run_analysis: QPushButton
                - frame: QFrame
                    - (Layout): QGridLayout
                            - frame_x_direction: QFrame
                                - (Layout): QGridLayout
                                        - lineEdit_acceleration_x_axis: QLineEdit
                                        - label_acc_unit_z: QLabel
                                        - label_acc_unit_y: QLabel
                                        - label_acc_z: QLabel
                                        - checkBox_self_weight_load: QCheckBox
                                        - label_acc_y: QLabel
                                        - lineEdit_acceleration_z_axis: QLineEdit
                                        - lineEdit_acceleration_y_axis: QLineEdit
                                        - label_acc_x: QLabel
                                        - label_acc_unit_x: QLabel
                                        - checkBox_external_loads: QCheckBox
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setupUi(self)
