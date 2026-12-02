import asyncio
import shlex
import struct
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock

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
            ["ERRO no áudio/FFmpeg: o stream terminou sem fornecer áudio audível."],
        )

    def test_audio_data_callback_runs_only_after_non_silent_pcm(self):
        source = Mock()
        source.read.side_effect = [
            b"\x00" * 4,
            struct.pack("<hh", 12000, -12000),
            struct.pack("<hh", 10000, -10000),
        ]
        on_audio_data = Mock()
        messages = []
        diagnostic_source = DiagnosticAudioSource(
            source,
            tempfile.TemporaryFile(),
            messages.append,
            on_audio_data,
        )

        self.assertEqual(diagnostic_source.read(), b"\x00" * 4)
        self.assertFalse(diagnostic_source.audio_received)
        self.assertEqual(
            diagnostic_source.read(),
            struct.pack("<hh", 12000, -12000),
        )
        self.assertEqual(
            diagnostic_source.read(),
            struct.pack("<hh", 10000, -10000),
        )
        diagnostic_source.cleanup()

        on_audio_data.assert_called_once_with()
        self.assertEqual(
            messages,
            [
                "Áudio PCM não silencioso recebido do FFmpeg "
                "(pico máximo 12000/32768)."
            ],
        )

    def test_quiet_pcm_is_reported_and_does_not_mark_playback_audible(self):
        source = Mock()
        source.read.return_value = struct.pack("<hh", 2, -2)
        on_audio_data = Mock()
        messages = []
        diagnostic_source = DiagnosticAudioSource(
            source,
            tempfile.TemporaryFile(),
            messages.append,
            on_audio_data,
        )

        for _ in range(150):
            diagnostic_source.read()

        self.assertFalse(diagnostic_source.audio_received)
        on_audio_data.assert_not_called()
        self.assertEqual(
            messages,
            [
                "AVISO no áudio/FFmpeg: os primeiros quadros estão quase "
                "silenciosos (pico máximo 2/32768)."
            ],
        )

        source.read.return_value = struct.pack("<hh", 12000, -12000)
        diagnostic_source.read()

        self.assertTrue(diagnostic_source.audio_received)
        on_audio_data.assert_called_once_with()
        self.assertEqual(
            messages[-1],
            "Áudio PCM não silencioso recebido do FFmpeg "
            "(pico máximo 12000/32768).",
        )

        diagnostic_source.cleanup()

    def test_voice_output_diagnostic_reports_permissions_and_mute_state(self):
        messages = []
        service = MusicBotService({}, on_log=messages.append)
        member = Mock()
        member.voice = Mock(mute=False, self_mute=False, suppress=False)
        channel = Mock()
        channel.permissions_for.return_value.speak = True
        guild = Mock(me=member)

        service._log_voice_output_state(guild, channel)

        self.assertEqual(
            messages,
            [
                "Diagnóstico Discord: permissão_falar=True; "
                "mutado_servidor=False; mutado_pelo_bot=False; "
                "suprimido_no_palco=False."
            ],
        )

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


class VoiceConnectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_reuses_guild_voice_client_missing_from_connection_cache(self):
        service = MusicBotService({})
        channel = Mock(id=123)
        channel.connect = AsyncMock()
        connection = Mock()
        connection.is_connected.return_value = True
        connection.channel = channel
        guild = Mock(id=456, voice_client=connection)

        result = await service._ensure_voice_connection(guild, channel)

        self.assertIs(result, connection)
        channel.connect.assert_not_awaited()
        self.assertIs(service.connections["456"], connection)

    async def test_parallel_actions_only_connect_once(self):
        service = MusicBotService({})
        channel = Mock(id=123)
        connection = Mock()
        connection.is_connected.return_value = True
        connection.channel = channel

        async def connect(**_kwargs):
            await asyncio.sleep(0.01)
            return connection

        channel.connect = AsyncMock(side_effect=connect)
        guild = Mock(id=456, voice_client=None)

        results = await asyncio.gather(
            service._ensure_voice_connection(guild, channel),
            service._ensure_voice_connection(guild, channel),
        )

        self.assertEqual(results, [connection, connection])
        channel.connect.assert_awaited_once()

    async def test_existing_connection_recovers_already_connected_error(self):
        service = MusicBotService({})
        channel = Mock(id=123)
        connection = Mock()
        connection.is_connected.return_value = True
        connection.channel = channel
        guild = Mock(id=456, voice_client=None)

        async def connect(**_kwargs):
            guild.voice_client = connection
            raise RuntimeError("Already connected to a voice channel.")

        channel.connect = AsyncMock(side_effect=connect)

        result = await service._ensure_voice_connection(guild, channel)

        self.assertIs(result, connection)
        self.assertIs(service.connections["456"], connection)

    async def test_moves_existing_connection_to_requested_channel(self):
        service = MusicBotService({})
        old_channel = Mock(id=123)
        channel = Mock(id=789, name="Novo canal")
        connection = Mock()
        connection.is_connected.return_value = True
        connection.channel = old_channel
        connection.is_playing.return_value = False
        connection.is_paused.return_value = False
        connection.move_to = AsyncMock()
        guild = Mock(id=456, voice_client=connection)

        result = await service._ensure_voice_connection(guild, channel)

        self.assertIs(result, connection)
        connection.move_to.assert_awaited_once_with(channel)

    async def test_connection_errors_propagate_when_no_existing_connection(self):
        service = MusicBotService({})
        channel = Mock(id=123)
        channel.connect = AsyncMock(side_effect=RuntimeError("Connection failed"))
        guild = Mock(id=456, voice_client=None)

        with self.assertRaisesRegex(RuntimeError, "Connection failed"):
            await service._ensure_voice_connection(guild, channel)


if __name__ == "__main__":
    unittest.main()
