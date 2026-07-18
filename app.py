"""Agente BI — interfaz de línea de comandos (CLI).

Punto de entrada delgado: arma el copiloto desde la configuración persistida,
pide credenciales y corre el loop de preguntas/respuestas en consola.
"""

from __future__ import annotations

import getpass

from config.settings import settings
from config.store import load_config
from core.copilot import Copilot, build_copilot

# Cantidad de líneas de historial a conservar (memoria conversacional).
_MAX_HISTORIAL = 16


def _leer_credenciales() -> tuple[str, str]:
    """Toma las credenciales del entorno o las pide de forma interactiva."""
    usuario = settings.pbi_user or input("📧 Usuario (email): ").strip()
    password = settings.pbi_password or getpass.getpass("🔑 Contraseña: ")
    return usuario, password


def main() -> None:
    print("=" * 60)
    print("⚡ Agente BI — Copilot BI")
    print("=" * 60)

    config = load_config()
    copilot = build_copilot(config)

    print(f"Modelos disponibles: {', '.join(config.model_names())}")
    print("Ingresá tus credenciales de Power BI:\n")

    usuario, password = _leer_credenciales()
    historial: list[str] = []

    print("\n✅ Credenciales cargadas. Iniciando copiloto...\n")

    while True:
        print("=" * 60)
        pregunta = input("💬 Tu pregunta (o 'salir' / 'limpiar'): ")
        print("=" * 60)

        comando = pregunta.strip().lower()
        if comando in ("salir", "exit", "quit"):
            print("¡Hasta luego!")
            break
        if comando in ("limpiar", "reset", "nueva consulta"):
            historial = []
            print("🧹 Contexto limpiado.\n")
            continue
        if not pregunta.strip():
            continue

        print("\n⚙️  Clasificando y generando DAX...")
        modelo, dax = copilot.generate_dax(pregunta, history=historial)

        historial += Copilot.history_lines(pregunta, dax)
        historial = historial[-_MAX_HISTORIAL:]

        print(f"\n📝 DAX ({modelo}):\n{dax}")
        print("─" * 40)
        print(f"\n🔌 Consultando Power BI (dataset: {config.get_model(modelo).catalog})...")

        conn = copilot.connection_for(modelo, config.xmla_server, usuario, password)
        result = copilot.run_dax(dax, modelo, conn)

        if result.ok and result.df is not None:
            print(f"\n✅ Resultado ({result.rows} filas):")
            print(result.df.to_string(index=False))
            print()
        else:
            print(f"\n❌ Error: {result.error}\n")


if __name__ == "__main__":
    main()
