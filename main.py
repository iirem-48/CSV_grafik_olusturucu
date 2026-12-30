"""Uygulama giriş noktası."""
import customtkinter

from app.ui.main_window import MainWindow


def main():
    customtkinter.set_appearance_mode("dark")
    customtkinter.set_default_color_theme("dark-blue")
    MainWindow().mainloop()


if __name__ == "__main__":
    main()
