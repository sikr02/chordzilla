# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'visual.ui'
##
## Created by: Qt User Interface Compiler version 6.12.0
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
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QPushButton, QSizePolicy,
    QToolButton, QVBoxLayout, QWidget)

from gui.editor_utils.visual_text_edit import VisualTextEdit

class Ui_Visual(object):
    def setupUi(self, Visual):
        if not Visual.objectName():
            Visual.setObjectName(u"Visual")
        Visual.resize(782, 666)
        self.verticalLayout = QVBoxLayout(Visual)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.transpose_up_button = QPushButton(Visual)
        self.transpose_up_button.setObjectName(u"transpose_up_button")
        icon = QIcon(QIcon.fromTheme(QIcon.ThemeIcon.GoUp))
        self.transpose_up_button.setIcon(icon)

        self.horizontalLayout.addWidget(self.transpose_up_button)

        self.transpose_down_button = QPushButton(Visual)
        self.transpose_down_button.setObjectName(u"transpose_down_button")
        icon1 = QIcon(QIcon.fromTheme(QIcon.ThemeIcon.GoDown))
        self.transpose_down_button.setIcon(icon1)

        self.horizontalLayout.addWidget(self.transpose_down_button)

        self.toolButton_3 = QToolButton(Visual)
        self.toolButton_3.setObjectName(u"toolButton_3")

        self.horizontalLayout.addWidget(self.toolButton_3)


        self.verticalLayout.addLayout(self.horizontalLayout)

        self.textEdit = VisualTextEdit(Visual)
        self.textEdit.setObjectName(u"textEdit")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.textEdit.sizePolicy().hasHeightForWidth())
        self.textEdit.setSizePolicy(sizePolicy)

        self.verticalLayout.addWidget(self.textEdit)


        self.retranslateUi(Visual)

        QMetaObject.connectSlotsByName(Visual)
    # setupUi

    def retranslateUi(self, Visual):
        Visual.setWindowTitle(QCoreApplication.translate("Visual", u"Form", None))
        self.transpose_up_button.setText(QCoreApplication.translate("Visual", u"Tranpose Up", None))
        self.transpose_down_button.setText(QCoreApplication.translate("Visual", u"Tranpose Down", None))
        self.toolButton_3.setText(QCoreApplication.translate("Visual", u"...", None))
    # retranslateUi

