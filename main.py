"""Entry point: SSL fix for PyInstaller + load .env + launch AppWindow."""
import os
import sys

# Fix SSL certificates when running as a PyInstaller bundled .exe
if getattr(sys, "frozen", False):
    meipass = getattr(sys, "_MEIPASS", "")
    cert_path = os.path.join(meipass, "certifi", "cacert.pem")
    if os.path.exists(cert_path):
        os.environ.setdefault("SSL_CERT_FILE", cert_path)
        os.environ.setdefault("REQUESTS_CA_BUNDLE", cert_path)

# Config module loads .env automatically on import
import config  # noqa: F401

from ui.app_window import AppWindow


def main():
    app = AppWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
