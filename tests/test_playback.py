from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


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
        self.kodi = SimpleNamespace(
            Player=Player,
            Monitor=lambda: self.monitor,
            getInfoLabel=lambda key: self.labels.get(key, ""),
            getCondVisibility=lambda key: False,
        )
        gui = SimpleNamespace(
            Dialog=lambda: SimpleNamespace(notification=self.notify), NOTIFICATION_INFO="info"
        )
        with patch.dict(sys.modules, xbmc=self.kodi, xbmcgui=gui):
            self.player = runpy.run_path(str(SERVICE))["player"]
        self.monitor.waitForAbort.assert_called_once_with()

    def check_banner(self, title=None, message=None):
        self.player.onAVStarted()
        if title is None:
            self.notify.assert_not_called()
        else:
            self.notify.assert_called_once_with(title, message, "info", 4000, False)

    def test_hdr10(self):
        self.labels.update({
            "VideoPlayer.VideoResolution": "4k",
            "VideoPlayer.VideoCodec": "hevc",
            "VideoPlayer.HdrType": "hdr10",
            "VideoPlayer.AudioCodec": "eac3",
            "VideoPlayer.AudioChannels": "6",
            "Player.Process(VideoFPS)": "23.976",
        })
        self.check_banner("4K · HEVC · HDR10", "23.976 fps · E-AC-3 · 6 ch")

    def test_dolby_vision(self):
        self.labels.update({
            "VideoPlayer.VideoResolution": "4k",
            "VideoPlayer.VideoCodec": "h265",
            "VideoPlayer.HdrType": "dolbyvision",
            "VideoPlayer.AudioCodec": "truehd",
            "VideoPlayer.AudioChannels": "6",
            "Player.Process(VideoFPS)": "23.976",
        })
        self.check_banner("4K · HEVC · Dolby Vision", "23.976 fps · TrueHD · 6 ch")

    def test_sdr(self):
        self.check_banner("1080 · H.264", "24 fps · AAC · 2 ch")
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
        self.check_banner("1080 · AV1", "24 fps · AAC · 2 ch")

    def test_ignore_empty_details(self):
        self.labels.clear()
        self.labels.update({"VideoPlayer.AudioChannels": "0", "Player.Process(VideoFPS)": "0.000"})
        self.check_banner()

    def test_partial_details(self):
        self.labels.clear()
        self.labels.update({"VideoPlayer.VideoCodec": "av1", "VideoPlayer.AudioCodec": "opus"})
        self.check_banner("AV1", "OPUS")
