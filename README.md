# Playback Details for Kodi

A Kodi service that shows a silent banner when a video starts. It works independently of the skin and playback source.

```text
4K · HEVC · Dolby Vision · 32.4 Mb/s
23.976 fps · EN TrueHD 6 ch · Greek subs
```

The banner uses the active stream details reported by Kodi. In this example the selected audio is English and the subtitles are Greek. The service skips live TV and audio-only playback. It makes no network requests and stores no viewing history.

## Configure the banner

Open **Settings → Add-ons → My add-ons → Services → Playback Details → Configure**. Save with **OK**. Changes apply to the next video in that profile.

- **Duration** defaults to six seconds. Choose 2–15 seconds in one-second steps.
- **Resolution** defaults to **Short** (4K). Choose **Exact** for dimensions such as 3840×1608 or **Off** to hide resolution. If dimensions are unavailable, **Exact** falls back to the short label.
- **Video** lets you toggle the video codec, HDR format, video bitrate and frame rate. The bitrate is the value reported for the video stream, in Mb/s or kb/s.
- **Audio and subtitles** lets you toggle the audio language, audio codec, channel count and subtitle status. Audio uses a two-letter code. When subtitle tracks exist, the banner shows the language name (or code if unavailable), “Subs on” for an unlabelled track, or “Subs off” when disabled.

All fields are enabled by default. Missing values are omitted. If every field is hidden or unavailable, no notification appears.

## Install

Tested on Kodi 21.2 (Omega). Install the repository once to receive updates through Kodi.

1. Download the [Playback Details repository ZIP](https://github.com/sokratisg/service.playbackdetails/releases/download/v0.2.1/repository.playbackdetails-1.0.1.zip) and make it available to Kodi.
2. Open **Settings → Add-ons → Install from zip file** and select the downloaded ZIP. If prompted, review the warning about unknown sources. You can turn that setting off again after installing the repository.
3. Choose **Install from repository → Playback Details Repository → Services → Playback Details → Install**.
4. Play a video. The notification appears after a short delay while Kodi reads the stream details.

If you installed the service manually, open **Playback Details → Versions** and select the version from **Playback Details Repository**. Leave **Auto-update** enabled to get new releases.

Kodi shares the add-on files across profiles. In each profile, use **My add-ons → Services → Playback Details** to enable or disable the notification.

## Tests and releases

Run the offline tests and build the release files with Python 3.9 or newer. No Kodi installation or third-party Python packages are needed.

```sh
python3 -m unittest discover -s tests -v
python3 package.py
```

GitHub Actions runs the tests on pull requests, pushes to `main` and version tags. To publish, update the version in `service.playbackdetails/addon.xml`, commit the change and push an annotated tag matching the version, e.g. `v0.2.0`. Use the tag message for the release notes.

The release job publishes the two ZIPs, the Kodi catalogue and SHA-256 checksums. Kodi reads the catalogue from the latest GitHub release. Each package URL points to a specific release so clients with an older catalogue can still fetch that version.

## License

Playback Details and its Kodi repository use the source-available [MIT + NO CLAUDE 1.0 license](LICENSE) (`MITNC-1.0`). Both ZIPs include the full license.

Section 2 excludes Anthropic, its affiliates and anyone acting on their behalf. Redistributors must preserve the exclusion. Under [section 2(c)](LICENSE#L61-L70), independent users can use their own tools, including Claude Code, for their own non-Anthropic purposes.
