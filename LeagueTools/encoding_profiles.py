"""Mode-specific H.264 options, separate from rendering and PCM generation."""

AMF_RATES = {
    "draft": ("4M", "6M"),
    "review": ("8M", "12M"),
    "final": ("16M", "24M"),
}

X264_CRF = {"draft": 25, "review": 21, "final": 18}


def video_options(mode, encoder):
    """Only the selected options enter video cache keys; PCM keys stay separate."""
    if encoder == "h264_amf":
        bitrate, peak = AMF_RATES[mode]
        return [
            "-c:v",
            "h264_amf",
            "-quality",
            "balanced",
            "-b:v",
            bitrate,
            "-maxrate",
            peak,
        ]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", X264_CRF[mode]]
