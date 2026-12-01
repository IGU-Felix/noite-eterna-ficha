import shlex
import tempfile
import unittest
from unittest.mock import Mock

from music_service import DiagnosticAudioSource, _format_ffmpeg_headers


class MusicServiceTests(unittest.TestCase):
    def test_ffmpeg_headers_are_passed_as_a_single_argument(self):
        headers = {
            "User-Agent": "Noite Eterna Browser",
            "Referer": "https://www.youtube.com/watch?v=example",
        }

        result = _format_ffmpeg_headers(headers)

        self.assertEqual(
            shlex.split(f"-headers {result}"),
            [
                "-headers",
                "User-Agent: Noite Eterna Browser\r\n"
                "Referer: https://www.youtube.com/watch?v=example\r\n",
            ],
        )

    def test_ffmpeg_headers_reject_invalid_names_and_newlines(self):
        result = _format_ffmpeg_headers({
            "Bad Header": "value",
            "Authorization": "safe\r\nInjected: value",
        })

        self.assertEqual(result, "")

    def test_ffmpeg_errors_are_reported_without_url_parameters(self):
        stderr = tempfile.TemporaryFile()
        stderr.write(
            b"[http] HTTP error 403 Forbidden: "
            b"https://media.example/audio?token=secret\n"
        )
        source = Mock()
        messages = []
        diagnostic_source = DiagnosticAudioSource(source, stderr, messages.append)

        diagnostic_source.cleanup()

        self.assertEqual(source.cleanup.call_count, 1)
        self.assertEqual(len(messages), 1)
        self.assertIn("HTTP error 403 Forbidden", messages[0])
        self.assertNotIn("token=secret", messages[0])


if __name__ == "__main__":
    unittest.main()
