import shlex
import tempfile
import unittest
from unittest.mock import Mock

from music_service import (
    DiagnosticAudioSource,
    MusicBotService,
    _format_ffmpeg_headers,
)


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

    def test_ffmpeg_end_without_audio_is_reported(self):
        source = Mock()
        source.read.return_value = b""
        messages = []
        diagnostic_source = DiagnosticAudioSource(
            source,
            tempfile.TemporaryFile(),
            messages.append,
        )

        self.assertEqual(diagnostic_source.read(), b"")
        diagnostic_source.cleanup()

        self.assertEqual(
            messages,
            ["ERRO no áudio/FFmpeg: o stream terminou sem fornecer áudio."],
        )

    def test_audio_data_callback_runs_only_after_first_nonempty_frame(self):
        source = Mock()
        source.read.side_effect = [b"", b"pcm", b"pcm"]
        on_audio_data = Mock()
        diagnostic_source = DiagnosticAudioSource(
            source,
            tempfile.TemporaryFile(),
            Mock(),
            on_audio_data,
        )

        self.assertEqual(diagnostic_source.read(), b"")
        self.assertEqual(diagnostic_source.read(), b"pcm")
        self.assertEqual(diagnostic_source.read(), b"pcm")
        diagnostic_source.cleanup()

        on_audio_data.assert_called_once_with()

    def test_status_reports_loading_until_audio_frames_arrive(self):
        service = MusicBotService({})
        connection = Mock()
        connection.is_playing.return_value = True
        service.connections["guild"] = connection
        service.current_urls["guild"] = "https://youtube.com/watch?v=example"
        service.current_durations["guild"] = 120
        service.playback_versions["guild"] = 1
        service.starting_playback.add("guild")

        loading_status = service._status_for_guild("guild")
        self.assertTrue(loading_status["carregando"])
        self.assertFalse(loading_status["reproduzindo"])

        service.starting_playback.clear()
        self.assertTrue(service._status_for_guild("guild")["carregando"])

        service._set_audio_started("guild", 1)
        playing_status = service._status_for_guild("guild")
        self.assertFalse(playing_status["carregando"])
        self.assertTrue(playing_status["reproduzindo"])

        service._mark_audio_finished("guild", 1, failed=True)
        failed_status = service._status_for_guild("guild")
        self.assertFalse(failed_status["carregando"])
        self.assertFalse(failed_status["reproduzindo"])
        self.assertIn("sem iniciar o áudio", failed_status["erro"])


if __name__ == "__main__":
    unittest.main()
