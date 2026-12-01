import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from updates import ReleaseUpdate, UpdateError, check_for_update, download_update


def release_response(tag, assets):
    response = Mock()
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=None)
    response.read.return_value = json.dumps({
        "tag_name": tag,
        "html_url": f"https://github.com/IGU-Felix/noite-eterna-ficha/releases/tag/{tag}",
        "assets": assets,
    }).encode("utf-8")
    return response


class DownloadResponse(io.BytesIO):
    def __init__(self, content):
        super().__init__(content)
        self.headers = {"Content-Length": str(len(content))}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


class UpdateTests(unittest.TestCase):
    def test_development_build_does_not_query_releases(self):
        with patch("updates.urllib.request.urlopen") as urlopen:
            self.assertIsNone(check_for_update("0.0.0+dev"))
        urlopen.assert_not_called()

    def test_latest_release_returns_linux_installer(self):
        asset = {
            "name": "Noite-Eterna-Linux-amd64.deb",
            "browser_download_url": "https://github.com/IGU-Felix/noite-eterna-ficha/releases/download/v1.2.0/Noite-Eterna-Linux-amd64.deb",
            "digest": "sha256:" + "a" * 64,
        }
        with (
            patch("updates.sys.platform", "linux"),
            patch("updates.platform.machine", return_value="x86_64"),
            patch("updates.urllib.request.urlopen", return_value=release_response("v1.2.0", [asset])),
        ):
            result = check_for_update("1.1.9")

        self.assertIsNotNone(result)
        self.assertEqual(result.version, "1.2.0")
        self.assertEqual(result.package_name, asset["name"])

    def test_latest_release_returns_windows_installer(self):
        asset = {
            "name": "Noite-Eterna-Windows-x64.exe",
            "browser_download_url": "https://github.com/IGU-Felix/noite-eterna-ficha/releases/download/v1.2.0/Noite-Eterna-Windows-x64.exe",
            "digest": "sha256:" + "a" * 64,
        }
        with (
            patch("updates.sys.platform", "win32"),
            patch(
                "updates.urllib.request.urlopen",
                return_value=release_response("v1.2.0", [asset]),
            ),
        ):
            result = check_for_update("1.1.9")

        self.assertIsNotNone(result)
        self.assertEqual(result.package_name, asset["name"])

    def test_same_version_does_not_require_release_asset(self):
        with patch(
            "updates.urllib.request.urlopen",
            return_value=release_response("v1.2.0", []),
        ):
            self.assertIsNone(check_for_update("1.2.0"))

    def test_unversioned_release_tag_is_reported(self):
        with patch(
            "updates.urllib.request.urlopen",
            return_value=release_response("release", []),
        ):
            with self.assertRaisesRegex(UpdateError, "tag versionada"):
                check_for_update("1.0.0")

    def test_download_checks_digest_and_debian_signature(self):
        content = b"!<arch>\ninstaller package"
        update = ReleaseUpdate(
            version="1.2.0",
            release_url="https://github.com/IGU-Felix/noite-eterna-ficha/releases/tag/v1.2.0",
            download_url="https://github.com/IGU-Felix/noite-eterna-ficha/releases/download/v1.2.0/Noite-Eterna-Linux-amd64.deb",
            sha256=hashlib.sha256(content).hexdigest(),
            package_name="Noite-Eterna-Linux-amd64.deb",
        )
        with tempfile.TemporaryDirectory() as directory:
            with patch("updates.urllib.request.urlopen", return_value=DownloadResponse(content)):
                package_path = download_update(update, Path(directory))
            self.assertEqual(package_path.read_bytes(), content)

    def test_download_rejects_digest_mismatch(self):
        content = b"!<arch>\ninstaller package"
        update = ReleaseUpdate(
            version="1.2.0",
            release_url="https://github.com/IGU-Felix/noite-eterna-ficha/releases/tag/v1.2.0",
            download_url="https://github.com/IGU-Felix/noite-eterna-ficha/releases/download/v1.2.0/Noite-Eterna-Linux-amd64.deb",
            sha256="0" * 64,
            package_name="Noite-Eterna-Linux-amd64.deb",
        )
        with tempfile.TemporaryDirectory() as directory:
            with patch("updates.urllib.request.urlopen", return_value=DownloadResponse(content)):
                with self.assertRaisesRegex(UpdateError, "SHA-256"):
                    download_update(update, Path(directory))

    def test_windows_download_checks_executable_signature(self):
        content = b"MZ" + b"windows installer"
        update = ReleaseUpdate(
            version="1.2.0",
            release_url="https://github.com/IGU-Felix/noite-eterna-ficha/releases/tag/v1.2.0",
            download_url="https://github.com/IGU-Felix/noite-eterna-ficha/releases/download/v1.2.0/Noite-Eterna-Windows-x64.exe",
            sha256=hashlib.sha256(content).hexdigest(),
            package_name="Noite-Eterna-Windows-x64.exe",
        )
        with tempfile.TemporaryDirectory() as directory:
            with patch("updates.urllib.request.urlopen", return_value=DownloadResponse(content)):
                package_path = download_update(update, Path(directory))
            self.assertEqual(package_path.suffix, ".exe")
            self.assertEqual(package_path.read_bytes(), content)


if __name__ == "__main__":
    unittest.main()
