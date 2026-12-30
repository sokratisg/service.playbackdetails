import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET


SERVICE = Path(__file__).resolve().parents[1] / "service.playbackdetails" / "service.py"


class Player:
    def isPlayingVideo(self):
        return True


class PlaybackTest(unittest.TestCase):
    def setUp(self):
        self.labels = {
            "VideoPlayer.VideoResolution": "1080",
            "VideoPlayer.VideoCodec": "h264",
            "VideoPlayer.AudioCodec": "aac",
            "VideoPlayer.AudioChannels": "2",
            "Player.Process(VideoFPS)": "24.000",
        }
        self.monitor = Mock()
        self.monitor.waitForAbort.return_value = False
        self.notify = Mock()
        settings = ET.parse(SERVICE.parent / "resources/settings.xml")
        self.settings = {s.get("id"): s.findtext("default") for s in settings.iter("setting")}
        strings = {30015: "{0} subs", 30016: "Subs on", 30017: "Subs off"}
        addon = SimpleNamespace(
            getSetting=self.settings.__getitem__, getLocalizedString=strings.__getitem__
        )
        self.conditions = set()
        self.rpc = Mock(return_value='{"result":{"currentvideostream":null}}')
        languages = {"eng": "en", "gre": "el", "und": "zv", "zxx": "zx", "mis": "zy", "mul": "zz"}
        self.kodi = SimpleNamespace(
            Player=Player,
            Monitor=lambda: self.monitor,
            getInfoLabel=lambda key: self.labels.get(key, ""),
            getCondVisibility=self.conditions.__contains__,
            executeJSONRPC=self.rpc,
            ISO_639_1=0,
            ENGLISH_NAME=2,
            convertLanguage=lambda code, fmt: (languages if fmt == 0 else {"el": "Greek"}).get(code, ""),
        )
        gui = SimpleNamespace(
            Dialog=lambda: SimpleNamespace(notification=self.notify), NOTIFICATION_INFO="info"
        )
        addons = SimpleNamespace(Addon=lambda: addon)
        with patch.dict(sys.modules, xbmc=self.kodi, xbmcgui=gui, xbmcaddon=addons):
            self.player = runpy.run_path(str(SERVICE))["player"]
        self.monitor.waitForAbort.assert_called_once_with()

    def check_banner(self, title=None, message=None, seconds=6):
        self.player.onAVStarted()
        if title is None:
            self.notify.assert_not_called()
        else:
            self.notify.assert_called_once_with(title, message, "info", seconds * 1000, False)

    def tagged_video(self):
        self.labels.update({
            "VideoPlayer.VideoResolution": "720",
            "VideoPlayer.VideoBitrate": "3543",
            "VideoPlayer.AudioLanguage": "eng",
            "VideoPlayer.SubtitlesLanguage": "gre",
            "Player.Process(VideoHeight)": "544",
        })
        self.conditions.update(("VideoPlayer.HasSubtitles", "VideoPlayer.SubtitlesEnabled"))
        self.rpc.return_value = '{"result":{"currentvideostream":{"width":1280,"height":536}}}'

    def test_exact_resolution_uses_active_stream_dimensions(self):
        self.tagged_video()
        self.settings["resolution"] = "exact"
        self.check_banner("1280×536 · H.264 · 3.5 Mb/s", "24 fps · EN AAC 2 ch · Greek subs")
        request = json.loads(self.rpc.call_args.args[0])
        self.assertEqual(request["method"], "Player.GetProperties")
        self.assertEqual(request["params"], {"playerid": 1, "properties": ["currentvideostream"]})

    def test_changed_settings_apply_on_next_video(self):
        self.tagged_video()
        self.settings["resolution"] = "exact"
        self.check_banner("1280×536 · H.264 · 3.5 Mb/s", "24 fps · EN AAC 2 ch · Greek subs")
        self.notify.reset_mock()
        self.rpc.reset_mock()
        self.settings.update(resolution="short", video_bitrate="false", audio_language="false",
                             subtitles="false", duration="4")
        self.check_banner("720 · H.264", "24 fps · AAC 2 ch", seconds=4)
        self.rpc.assert_not_called()

    def test_hide_original_fields_independently(self):
        self.tagged_video()
        self.labels["VideoPlayer.HdrType"] = "hdr10"
        self.settings.update(resolution="off", video_codec="false", hdr="false",
                             frame_rate="false", audio_codec="false", channels="false")
        self.check_banner("3.5 Mb/s", "EN · Greek subs")
        self.rpc.assert_not_called()

    def test_hide_all_fields(self):
        self.tagged_video()
        self.labels["VideoPlayer.HdrType"] = "hdr10"
        self.settings.update({key: "false" for key in self.settings if key != "duration"})
        self.settings["resolution"] = "off"
        self.check_banner()

    def test_only_subtitles_selected(self):
        self.tagged_video()
        self.settings.update(resolution="off", video_codec="false", hdr="false",
                             video_bitrate="false", frame_rate="false", audio_language="false",
                             audio_codec="false", channels="false")
        self.check_banner("Playback", "Greek subs")

    def test_only_resolution_available(self):
        self.settings["resolution"] = "exact"
        self.labels = {"VideoPlayer.VideoResolution": "4k"}
        self.rpc.side_effect = RuntimeError("Player unavailable")
        self.check_banner("4K", "")

    def test_subtitles_off_do_not_show_selected_language(self):
        self.tagged_video()
        self.conditions.remove("VideoPlayer.SubtitlesEnabled")
        self.labels["VideoPlayer.AudioLanguage"] = "und"
        self.check_banner("720 · H.264 · 3.5 Mb/s", "24 fps · AAC 2 ch · Subs off")

    def test_unknown_subtitle_language_and_low_bitrate(self):
        self.tagged_video()
        self.labels["VideoPlayer.SubtitlesLanguage"] = "und"
        self.labels["VideoPlayer.VideoBitrate"] = "850"
        self.check_banner("720 · H.264 · 850 kb/s", "24 fps · EN AAC 2 ch · Subs on")

    def test_internal_language_codes_are_not_languages(self):
        for language in ("und", "zxx", "mis", "mul"):
            with self.subTest(language=language):
                self.labels["VideoPlayer.AudioLanguage"] = language
                self.notify.reset_mock()
                self.check_banner("1080 · H.264", "24 fps · AAC 2 ch")

    def test_unavailable_stream_details(self):
        self.settings["resolution"] = "exact"
        for reply, bitrate in [('{"error":{"code":-32100}}', "0"), ("", "unknown"),
                               ('{"result":{"currentvideostream":{"width":0,"height":1080}}}', "")]:
            with self.subTest(reply=reply):
                self.rpc.return_value = reply
                self.labels["VideoPlayer.VideoBitrate"] = bitrate
                self.notify.reset_mock()
                self.check_banner("1080 · H.264", "24 fps · AAC 2 ch")

    def test_duration_limits_and_invalid_overrides(self):
        for setting, seconds in [("2", 2), ("15", 15), ("1", 6), ("16", 6), ("bad", 6)]:
            with self.subTest(setting=setting):
                self.settings["duration"] = setting
                self.notify.reset_mock()
                self.check_banner("1080 · H.264", "24 fps · AAC 2 ch", seconds)

    def test_hdr10(self):
        self.labels.update({
            "VideoPlayer.VideoResolution": "4k",
            "VideoPlayer.VideoCodec": "hevc",
            "VideoPlayer.HdrType": "hdr10",
            "VideoPlayer.AudioCodec": "eac3",
            "VideoPlayer.AudioChannels": "6",
            "Player.Process(VideoFPS)": "23.976",
        })
        self.check_banner("4K · HEVC · HDR10", "23.976 fps · E-AC-3 6 ch")

    def test_default_bitrate_and_languages(self):
        self.tagged_video()
        self.labels["VideoPlayer.VideoBitrate"] = "32400"
        self.labels.update({
            "VideoPlayer.VideoResolution": "4k",
            "VideoPlayer.VideoCodec": "h265",
            "VideoPlayer.HdrType": "dolbyvision",
            "VideoPlayer.AudioCodec": "truehd",
            "VideoPlayer.AudioChannels": "6",
            "Player.Process(VideoFPS)": "23.976",
        })
        self.check_banner("4K · HEVC · Dolby Vision · 32.4 Mb/s",
                          "23.976 fps · EN TrueHD 6 ch · Greek subs")
        self.rpc.assert_not_called()

    def test_sdr(self):
        self.check_banner("1080 · H.264", "24 fps · AAC 2 ch")
        self.monitor.waitForAbort.assert_called_with(1.5)

    def test_ignore_audio(self):
        with patch.object(self.player, "isPlayingVideo", return_value=False):
            self.check_banner()

    def test_ignore_live_tv(self):
        self.kodi.getCondVisibility = lambda label: label == "VideoPlayer.Content(livetv)"
        self.check_banner()

    def test_stopped_before_banner(self):
        with patch.object(self.player, "isPlayingVideo", side_effect=[True, False]):
            self.check_banner()

    def test_shutdown(self):
        self.monitor.waitForAbort.return_value = True
        self.check_banner()

    def test_quick_skip_only_shows_latest_video(self):
        def skip(seconds):
            self.monitor.waitForAbort.side_effect = None
            self.labels["VideoPlayer.VideoCodec"] = "av1"
            self.player.onAVStarted()
            return False

        self.monitor.waitForAbort.side_effect = skip
        self.check_banner("1080 · AV1", "24 fps · AAC 2 ch")

    def test_ignore_empty_details(self):
        self.labels.clear()
        self.labels.update({"VideoPlayer.AudioChannels": "0", "Player.Process(VideoFPS)": "0.000"})
        self.check_banner()

    def test_partial_details(self):
        self.labels.clear()
        self.labels.update({"VideoPlayer.VideoCodec": "av1", "VideoPlayer.AudioCodec": "opus"})
        self.check_banner("AV1", "OPUS")
