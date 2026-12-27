"""Abre o ZIP de um projeto em uma pasta nova, sem executar nada do que está nele.

Uso: python3 -I abrir_zip.py <arquivo.zip> <pasta nova>

Só usa a biblioteca padrão e não acessa a internet. Recusa ZIP com caminhos, links ou
compressão perigosos. Não copia .env, node_modules, .git nem resultados de build.
"""

import argparse
import os
import shutil
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    if sys.version_info < (3, 11):  # noqa: UP036 - roda no Python do usuário
        sys.stderr.write("A abertura do ZIP precisa do Python 3.11 ou mais novo.\n")
        return 3
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from publicador_core.project_archive import IntakeError, IntakeLimits, extract_project

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description="Abre o ZIP do projeto com segurança.")
    parser.add_argument("zip")
    parser.add_argument("pasta")
    options = parser.parse_args(argv)
    # O arquivo pode vir com node_modules: ele é grande, mas nada disso é copiado.
    limits = IntakeLimits(max_archive_bytes=200 * 1024 * 1024, max_entries=200_000)
    source = Path(os.path.realpath(options.zip))
    target = Path(os.path.realpath(options.pasta))
    if target.exists():
        sys.stdout.write("ERRO: a pasta de destino já existe. Escolha uma pasta nova.\n")
        return 2
    try:
        if source.stat().st_size > limits.max_archive_bytes:
            raise IntakeError("ARCHIVE_TOO_LARGE")
        data = source.read_bytes()
        target.mkdir(parents=True)
    except OSError:
        sys.stdout.write("ERRO: não foi possível ler o ZIP ou criar a pasta.\n")
        return 2
    except IntakeError as error:
        sys.stdout.write(f"ERRO: {error}\n")
        return 2
    try:
        receipt = extract_project(data, target, limits)
    except IntakeError as error:
        shutil.rmtree(target, ignore_errors=True)
        sys.stdout.write(f"ERRO: {error}\n")
        return 2
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    sys.stdout.write(
        f"Projeto aberto: {receipt.files_stored} arquivos.\n"
        f"Ignorados (dependências ou build): {receipt.skipped_dependencies_or_build}.\n"
        f"Arquivos .env descartados sem ler: {receipt.discarded_env_files}.\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
