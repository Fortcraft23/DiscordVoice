"""python -m discordvoz            → abre el panel (ventana)
python -m discordvoz --consola    → modo consola (admite --dump, --voces, --demo, --fish ID, --sapi)"""
import sys


def main():
    if "--consola" in sys.argv:
        sys.argv.remove("--consola")
        from .cli import main as consola

        return consola()
    from .ui.panel import main as panel

    return panel()


if __name__ == "__main__":
    main()
