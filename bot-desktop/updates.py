"""Release checks and installer downloads for desktop builds."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path


RELEASES_URL = "https://api.github.com/repos/IGU-Felix/noite-eterna-ficha/releases/latest"
USER_AGENT = "Noite-Eterna-Desktop-Updater"
MAX_PACKAGE_BYTES = 500 * 1024 * 1024
VERSION_PATTERN = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
SHA256_PATTERN = re.compile(r"^sha256:([a-fA-F0-9]{64})$")


class UpdateError(RuntimeError):
    """A release could not be checked, downloaded, or installed."""


@dataclass(frozen=True)
class ReleaseUpdate:
    version: str
    release_url: str
    download_url: str
    sha256: str
    package_name: str


def _version_parts(version: str) -> tuple[int, int, int]:
    match = VERSION_PATTERN.fullmatch(version)
    if not match:
        raise UpdateError(
            f"A versão '{version}' não segue o padrão esperado (MAJOR.MINOR.PATCH)."
        )
    return tuple(int(part) for part in match.groups())


def check_for_update(current_version: str) -> ReleaseUpdate | None:
    if current_version.endswith("+dev"):
        return None

    current_parts = _version_parts(current_version)
    request = urllib.request.Request(
        RELEASES_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            release = json.loads(response.read().decode("utf-8"))
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        OSError,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as erro:
        raise UpdateError(f"Não foi possível consultar o GitHub: {erro}") from erro

    if not isinstance(release, dict):
        raise UpdateError("A resposta do GitHub não contém uma release válida.")

    tag = release.get("tag_name")
    if not isinstance(tag, str) or not tag.startswith("v"):
        raise UpdateError(
            "A release mais recente não usa uma tag versionada no formato vMAJOR.MINOR.PATCH."
        )
    latest_version = tag[1:]
    latest_parts = _version_parts(latest_version)
    if latest_parts <= current_parts:
        return None

    if sys.platform.startswith("linux"):
        if platform.machine().lower() not in {"x86_64", "amd64"}:
            raise UpdateError("A atualização automática está disponível somente para Linux amd64.")
        asset_name = "Noite-Eterna-Linux-amd64.deb"
    elif sys.platform == "win32":
        asset_name = "Noite-Eterna-Windows-x64.exe"
    else:
        raise UpdateError("A atualização automática não está disponível para este sistema.")
    assets = release.get("assets")
    if not isinstance(assets, list):
        raise UpdateError("A release não contém uma lista de arquivos para download.")
    asset = next(
        (
            item
            for item in assets
            if isinstance(item, dict) and item.get("name") == asset_name
        ),
        None,
    )
    if asset is None:
        raise UpdateError(
            f"A release {tag} não contém o pacote {asset_name}."
        )

    download_url = asset.get("browser_download_url")
    parsed_url = urllib.parse.urlparse(download_url if isinstance(download_url, str) else "")
    if parsed_url.scheme != "https" or parsed_url.hostname != "github.com":
        raise UpdateError("O endereço do pacote de atualização não é confiável.")

    digest_match = SHA256_PATTERN.fullmatch(str(asset.get("digest") or ""))
    if digest_match is None:
        raise UpdateError("A release não publicou um SHA-256 válido para o pacote.")

    release_url = release.get("html_url")
    if not isinstance(release_url, str) or not release_url.startswith(
        "https://github.com/IGU-Felix/noite-eterna-ficha/"
    ):
        raise UpdateError("O endereço da página da release não é válido.")

    return ReleaseUpdate(
        version=latest_version,
        release_url=release_url,
        download_url=download_url,
        sha256=digest_match.group(1).lower(),
        package_name=asset_name,
    )


def download_update(update: ReleaseUpdate, cache_directory: Path) -> Path:
    suffix = ".exe" if update.package_name.endswith(".exe") else ".deb"
    package_path = cache_directory / f"noite-eterna_{update.version}{suffix}"
    temporary_path = cache_directory / f".{package_path.name}.part"
    request = urllib.request.Request(
        update.download_url,
        headers={"User-Agent": USER_AGENT},
    )
    digest = hashlib.sha256()
    total_bytes = 0

    try:
        cache_directory.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(request, timeout=30) as response:
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_PACKAGE_BYTES:
                raise UpdateError("O pacote de atualização excede o tamanho permitido.")
            with temporary_path.open("wb") as package_file:
                while True:
                    chunk = response.read(64 * 1024)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > MAX_PACKAGE_BYTES:
                        raise UpdateError("O pacote de atualização excede o tamanho permitido.")
                    digest.update(chunk)
                    package_file.write(chunk)
        if total_bytes < 8 or digest.hexdigest() != update.sha256:
            raise UpdateError("A verificação SHA-256 do pacote falhou.")
        with temporary_path.open("rb") as package_file:
            expected_signature = b"MZ" if suffix == ".exe" else b"!<arch>\n"
            if package_file.read(len(expected_signature)) != expected_signature:
                raise UpdateError("O arquivo baixado não corresponde ao instalador esperado.")
        os.replace(temporary_path, package_path)
        return package_path
    except UpdateError:
        raise
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        OSError,
        ValueError,
    ) as erro:
        raise UpdateError(f"Não foi possível baixar o pacote de atualização: {erro}") from erro
    finally:
        try:
            temporary_path.unlink()
        except FileNotFoundError:
            pass


def install_update(package_path: Path, installation_directory: Path | None = None) -> None:
    if os.name == "nt":
        if installation_directory is None:
            raise UpdateError("Não foi possível localizar a instalação atual do aplicativo.")
        try:
            subprocess.Popen(
                [
                    str(package_path),
                    "--update",
                    str(installation_directory),
                    "--wait-pid",
                    str(os.getpid()),
                ]
            )
        except OSError as erro:
            raise UpdateError(f"Não foi possível iniciar o instalador do Windows: {erro}") from erro
        return

    if shutil.which("pkexec") is None:
        raise UpdateError(
            "O comando pkexec não está instalado. Baixe o pacote Debian pela página da release e instale-o manualmente."
        )

    try:
        result = subprocess.run(
            ["pkexec", "apt-get", "install", "-y", "--", str(package_path)],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as erro:
        raise UpdateError(f"Não foi possível iniciar o instalador do sistema: {erro}") from erro

    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        if not details:
            details = f"código de saída {result.returncode}"
        raise UpdateError(f"A instalação da atualização falhou: {details}")
