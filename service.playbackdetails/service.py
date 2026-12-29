import xbmc
import xbmcgui


class PlaybackDetails(xbmc.Player):
    def onAVStarted(self):
        # Kodi can dispatch another playback callback while waitForAbort runs.
        started = self.latest = object()
        if not self.isPlayingVideo() or xbmc.getCondVisibility("VideoPlayer.Content(livetv)"):
            return
        # Allow stream labels to settle and the TV to switch display modes.
        if monitor.waitForAbort(1.5) or started is not self.latest or not self.isPlayingVideo():
            return

        resolution = xbmc.getInfoLabel("VideoPlayer.VideoResolution").upper()
        video = xbmc.getInfoLabel("VideoPlayer.VideoCodec").upper()
        hdr = xbmc.getInfoLabel("VideoPlayer.HdrType").upper()
        audio = xbmc.getInfoLabel("VideoPlayer.AudioCodec").upper()
        channels = xbmc.getInfoLabel("VideoPlayer.AudioChannels")
        fps = xbmc.getInfoLabel("Player.Process(VideoFPS)")

        video = {"H264": "H.264", "H265": "HEVC"}.get(video, video)
        hdr = {"DOLBYVISION": "Dolby Vision"}.get(hdr, hdr)
        audio = {"EAC3": "E-AC-3", "AC3": "AC-3", "TRUEHD": "TrueHD"}.get(audio, audio)
        rate = fps.rstrip("0").rstrip(".") if "." in fps else fps
        details = [
            rate + " fps" if rate and rate != "0" else "",
            audio,
            channels + " ch" if channels and channels != "0" else "",
        ]
        heading = " · ".join(filter(None, (resolution, video, hdr)))
        message = " · ".join(filter(None, details))
        if heading or message:
            xbmcgui.Dialog().notification(
                heading or "Playback", message, xbmcgui.NOTIFICATION_INFO, 4000, False
            )


monitor = xbmc.Monitor()
player = PlaybackDetails()
monitor.waitForAbort()
