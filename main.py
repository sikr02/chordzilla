import sys
from PySide6.QtWidgets import QApplication

from gui.chordzilla import Chordzilla


def main():
    app = QApplication(sys.argv)
    win = Chordzilla()
    win.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
