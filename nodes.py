import base64
import io
import json
import os
import re
import time
import urllib.request
from urllib.error import HTTPError

from PIL import Image


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def call(path, body=None, key=None):
    token = os.getenv("VGENV_API_KEY")
    if not token:
        raise ValueError("Set VGENV_API_KEY in the ComfyUI server environment.")
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    if key:
        headers["Idempotency-Key"] = "comfy-" + key
    req = urllib.request.Request(
        "https://api.vgenv.com/v3/videos" + path,
        data=json.dumps(body).encode() if body else None,
        headers=headers,
    )
    with urllib.request.build_opener(NoRedirect).open(req, timeout=30) as r:
        return json.load(r)


def encode(frame):
    buf = io.BytesIO()
    Image.fromarray(
        (frame.detach().cpu().numpy().clip(0, 1) * 255).astype("uint8")
    ).save(buf, "PNG")
    if buf.tell() > 5 * 1024 * 1024:
        raise ValueError("Resize image to fit the 5 MiB limit")
    return {
        "type": "image_url",
        "image_url": {
            "url": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        },
    }


def payload(prompt, tier, duration, mode, images=None):
    body = {
        "model": "base",
        "tier": tier,
        "resolution": "768p",
        "aspect_ratio": "16:9",
        "duration": duration,
        "prompt": prompt,
    }
    if mode == "image":
        if images is None or len(images) != 1:
            raise ValueError("Provide one first frame")
        body["frame_images"] = [{**encode(images[0]), "frame_type": "first_frame"}]
    elif mode == "reference":
        if images is None or not 1 <= len(images) <= 9:
            raise ValueError("Provide 1–9 reference images")
        body["reference_images"] = [encode(frame) for frame in images]
    return body


class Quote:
    CATEGORY = "vgenv"
    FUNCTION = "execute"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING",)
    DESCRIPTION = (
        "Send the prompt and optional images to vgenv for a quote. No paid job."
    )

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True}),
                "tier": (["swift", "fast", "standard", "enhanced", "quality"],),
                "duration": ("INT", {"default": 5, "min": 2, "max": 15}),
            },
            "optional": {
                "images": ("IMAGE",),
                "mode": (["text", "image", "reference"],),
            },
        }

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")

    def execute(self, prompt, tier, duration, mode="text", images=None):
        p = call("/quote", payload(prompt, tier, duration, mode, images))["price"]
        text = f"{p['currency']} {p['amount_micros'] / 1000000:.6f}"
        return {"ui": {"text": [text]}, "result": (text,)}


def poll(video, interrupt):
    vid = video["id"]
    if not re.fullmatch("[a-zA-Z0-9_-]+", vid):
        raise ValueError("Invalid video ID")
    deadline = time.monotonic() + 1800
    while video["status"] in ("preparing", "queued", "running"):
        if time.monotonic() > deadline:
            raise TimeoutError("Check video " + vid)
        interrupt()
        time.sleep(8)
        try:
            video = call("/" + vid)
        except HTTPError as e:
            if e.code != 429:
                raise
            delay = e.headers.get("Retry-After", "")
            time.sleep(min(120, int(delay)) if delay.isdigit() else 10)
    if video["status"] != "succeeded":
        raise RuntimeError(vid + " " + video["status"])
    return video["output"]["url"]


class Generate(Quote):
    mode = "text"
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_id")
    DESCRIPTION = "Paid remote generation. Requires server opt-in and a unique submission key. Retrying with the same key reuses the request."

    @classmethod
    def INPUT_TYPES(cls):
        fields = super().INPUT_TYPES()["required"]
        if cls.mode != "text":
            fields["images"] = ("IMAGE",)
        fields.update(
            submission_key=("STRING", {"default": ""}),
            confirm_paid=("BOOLEAN", {"default": False}),
        )
        return {"required": fields}

    def execute(
        self, prompt, tier, duration, submission_key, confirm_paid, images=None
    ):
        if (
            not confirm_paid
            or os.getenv("VGENV_ALLOW_PAID") != "1"
            or not re.fullmatch("[a-zA-Z0-9_-]{8,80}", submission_key)
        ):
            raise ValueError(
                "Paid job requires VGENV_ALLOW_PAID=1, confirm_paid and a unique 8–80 character key"
            )
        from comfy.model_management import throw_exception_if_processing_interrupted
        from comfy_api.latest import InputImpl

        body = payload(prompt, tier, duration, self.mode, images)
        video = call("", body, submission_key)
        print("vgenv video", video["id"])
        url = poll(video, throw_exception_if_processing_interrupted)
        if not url.startswith("https://"):
            raise ValueError("Expected HTTPS video")
        with urllib.request.build_opener(NoRedirect).open(url, timeout=90) as r:
            data = r.read(256 * 1024 * 1024 + 1)
        if len(data) > 256 * 1024 * 1024:
            raise ValueError("Video exceeds 256 MiB")
        return (InputImpl.VideoFromFile(io.BytesIO(data)), video["id"])


class ImageVideo(Generate):
    mode = "image"


class ReferenceVideo(Generate):
    mode = "reference"


NODE_CLASS_MAPPINGS = {
    "VgenvQuote": Quote,
    "VgenvText": Generate,
    "VgenvImage": ImageVideo,
    "VgenvReference": ReferenceVideo,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "VgenvQuote": "vgenv · Estimate Cost",
    "VgenvText": "vgenv · Text to Video",
    "VgenvImage": "vgenv · Image to Video",
    "VgenvReference": "vgenv · Reference to Video",
}
