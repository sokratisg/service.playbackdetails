import json

import xbmc
import xbmcaddon
import xbmcgui


def resolution(mode):
    if mode == "off":
        return ""
    if mode == "exact":
        # Decoder dimensions can include padding, e.g. 544 lines for a 536-line stream.
        request = {
            "jsonrpc": "2.0", "id": 1, "method": "Player.GetProperties",
            "params": {"playerid": 1, "properties": ["currentvideostream"]},
        }
        try:
            reply = json.loads(xbmc.executeJSONRPC(json.dumps(request)))
            stream = reply["result"]["currentvideostream"]
            width, height = stream["width"], stream["height"]
            if width > 0 and height > 0:
                return f"{width}×{height}"
        except (KeyError, TypeError, ValueError, RuntimeError):
            pass
    return xbmc.getInfoLabel("VideoPlayer.VideoResolution").upper()


def video_bitrate():
    value = xbmc.getInfoLabel("VideoPlayer.VideoBitrate")
    kbps = int(value) if value.isdecimal() else 0
    if not kbps:
        return ""
    if kbps < 1000:
        return f"{kbps} kb/s"
    return f"{kbps / 1000:.1f} Mb/s"


def language(label):
    code = xbmc.convertLanguage(xbmc.getInfoLabel(label), xbmc.ISO_639_1).upper()
    # Kodi uses these internal codes for undetermined, non-linguistic, uncoded and mixed tracks.
    return "" if code in {"ZV", "ZX", "ZY", "ZZ"} else code


def subtitle_status(addon):
    if not xbmc.getCondVisibility("VideoPlayer.HasSubtitles"):
        return ""
    if not xbmc.getCondVisibility("VideoPlayer.SubtitlesEnabled"):
        return addon.getLocalizedString(30017)
    code = language("VideoPlayer.SubtitlesLanguage")
    if not code:
        return addon.getLocalizedString(30016)
    name = xbmc.convertLanguage(code.lower(), xbmc.ENGLISH_NAME)
    return addon.getLocalizedString(30015).format(name or code)


class PlaybackDetails(xbmc.Player):
    def onAVStarted(self):
        # Kodi can dispatch another playback callback while waitForAbort runs.
        started = self.latest = object()
        if not self.isPlayingVideo() or xbmc.getCondVisibility("VideoPlayer.Content(livetv)"):
            return
        # Allow stream labels to settle and the TV to switch display modes.
        if monitor.waitForAbort(1.5) or started is not self.latest or not self.isPlayingVideo():
            return

        addon = xbmcaddon.Addon()
        setting = addon.getSetting

        def label(field, name):
            return xbmc.getInfoLabel(name) if setting(field) == "true" else ""

        size = resolution(setting("resolution"))
        video = label("video_codec", "VideoPlayer.VideoCodec").upper()
        hdr = label("hdr", "VideoPlayer.HdrType").upper()
        bitrate = video_bitrate() if setting("video_bitrate") == "true" else ""
        fps = label("frame_rate", "Player.Process(VideoFPS)")
        lang = language("VideoPlayer.AudioLanguage") if setting("audio_language") == "true" else ""
        audio = label("audio_codec", "VideoPlayer.AudioCodec").upper()
        channels = label("channels", "VideoPlayer.AudioChannels")
        subs = subtitle_status(addon) if setting("subtitles") == "true" else ""

        video = {"H264": "H.264", "H265": "HEVC"}.get(video, video)
        hdr = {"DOLBYVISION": "Dolby Vision"}.get(hdr, hdr)
        audio = {"EAC3": "E-AC-3", "AC3": "AC-3", "TRUEHD": "TrueHD"}.get(audio, audio)
        channels = channels + " ch" if channels and channels != "0" else ""
        rate = fps.rstrip("0").rstrip(".") if "." in fps else fps
        details = [
            rate + " fps" if rate and rate != "0" else "",
            " ".join(filter(None, (lang, audio, channels))),
            subs,
        ]
        heading = " · ".join(filter(None, (size, video, hdr, bitrate)))
        message = " · ".join(filter(None, details))
        if heading or message:
            seconds = setting("duration")
            duration = int(seconds) if seconds.isdecimal() else 6
            if not 2 <= duration <= 15:
                duration = 6
            xbmcgui.Dialog().notification(
                heading or "Playback", message, xbmcgui.NOTIFICATION_INFO, duration * 1000, False
            )


monitor = xbmc.Monitor()
player = PlaybackDetails()
monitor.waitForAbort()
