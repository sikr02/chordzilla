# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'editor.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QPlainTextEdit,
    QSizePolicy, QToolButton, QVBoxLayout, QWidget)

class Ui_Editor(object):
    def setupUi(self, Editor):
        if not Editor.objectName():
            Editor.setObjectName(u"Editor")
        Editor.resize(738, 619)
        self.verticalLayout = QVBoxLayout(Editor)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.edit_title_button = QToolButton(Editor)
        self.edit_title_button.setObjectName(u"edit_title_button")

        self.horizontalLayout.addWidget(self.edit_title_button)

        self.edit_key_button = QToolButton(Editor)
        self.edit_key_button.setObjectName(u"edit_key_button")

        self.horizontalLayout.addWidget(self.edit_key_button)

        self.edit_tempo_button = QToolButton(Editor)
        self.edit_tempo_button.setObjectName(u"edit_tempo_button")

        self.horizontalLayout.addWidget(self.edit_tempo_button)

        self.edit_duration_button = QToolButton(Editor)
        self.edit_duration_button.setObjectName(u"edit_duration_button")

        self.horizontalLayout.addWidget(self.edit_duration_button, 0, Qt.AlignmentFlag.AlignLeft)

        self.line = QFrame(Editor)
        self.line.setObjectName(u"line")
        self.line.setFrameShape(QFrame.Shape.VLine)
        self.line.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout.addWidget(self.line)

        self.toolButton_3 = QToolButton(Editor)
        self.toolButton_3.setObjectName(u"toolButton_3")
        icon = QIcon(QIcon.fromTheme(u"preferences-desktop-accessibility"))
        self.toolButton_3.setIcon(icon)

        self.horizontalLayout.addWidget(self.toolButton_3)


        self.verticalLayout.addLayout(self.horizontalLayout)

        self.plainTextEdit = QPlainTextEdit(Editor)
        self.plainTextEdit.setObjectName(u"plainTextEdit")
        self.plainTextEdit.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout.addWidget(self.plainTextEdit)


        self.retranslateUi(Editor)

        QMetaObject.connectSlotsByName(Editor)
    # setupUi

    def retranslateUi(self, Editor):
        Editor.setWindowTitle(QCoreApplication.translate("Editor", u"Form", None))
        self.edit_title_button.setText(QCoreApplication.translate("Editor", u"Edit Title", None))
        self.edit_key_button.setText(QCoreApplication.translate("Editor", u"Edit Key", None))
        self.edit_tempo_button.setText(QCoreApplication.translate("Editor", u"Edit Tempo", None))
        self.edit_duration_button.setText(QCoreApplication.translate("Editor", u"Edit Duration", None))
        self.toolButton_3.setText("")
    # retranslateUi

