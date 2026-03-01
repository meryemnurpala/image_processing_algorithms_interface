import sys
from PyQt5.QtWidgets import QApplication
from core.logger import setup_logging
from app.window import MainWindow

def main():
    setup_logging()
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
