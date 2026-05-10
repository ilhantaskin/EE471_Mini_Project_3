"""
RoboMunch - Flask Backend

This backend forwards /paint and /chat requests to the
Hugging Face Inference API. This avoids downloading large
local models and removes the need for a local CUDA setup.
"""

import base64
import io
import os

from flask import Flask, jsonify, request
from flask_cors import CORS
from huggingface_hub import InferenceClient

app = Flask(__name__, static_folder=".", static_url_path="")
CORS(app)

IMAGE_MODEL = os.environ.get(
    "HF_IMAGE_MODEL",
    "black-forest-labs/FLUX.1-schnell",
).strip()
CHAT_MODEL = os.environ.get(
    "HF_CHAT_MODEL",
    "HuggingFaceTB/SmolLM2-360M-Instruct",
).strip()
IMAGE_PROVIDER = os.environ.get("HF_IMAGE_PROVIDER", "auto").strip() or "auto"
CHAT_PROVIDER = os.environ.get("HF_CHAT_PROVIDER", "auto").strip() or "auto"


def get_hf_token():
    token = os.environ.get("HF_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "HF_TOKEN was not found. Set it in PowerShell with "
            "$env:HF_TOKEN='hf_...'."
        )
    return token


def get_inference_client(provider):
    return InferenceClient(
        provider=provider,
        api_key=get_hf_token(),
        timeout=600,
    )


def get_image_candidates():
    candidates = []

    if IMAGE_MODEL:
        candidates.append((IMAGE_MODEL, IMAGE_PROVIDER))

    # Official text-to-image example shown in the HF docs for hf-inference.
    candidates.append(("black-forest-labs/FLUX.1-schnell", "hf-inference"))

    # Last resort: try the provider's default text-to-image model.
    candidates.append((None, "hf-inference"))

    unique = []
    seen = set()
    for model, provider in candidates:
        key = (model or "", provider)
        if key not in seen:
            seen.add(key)
            unique.append((model, provider))
    return unique


def generate_image(prompt):
    errors = []

    for model, provider in get_image_candidates():
        client = get_inference_client(provider)

        try:
            kwargs = {
                "prompt": prompt,
                "guidance_scale": 7.5,
                "height": 512,
                "width": 512,
                "num_inference_steps": 25,
            }
            if model:
                kwargs["model"] = model

            image = client.text_to_image(**kwargs)
            return image, model, provider
        except Exception as exc:
            text = str(exc).strip() or repr(exc)
            if "402 Payment Required" in text:
                text = (
                    f"{text}\nThe selected model is paid or your credits are exhausted. "
                    "Trying a free or more compatible fallback model."
                )
            errors.append(f"{model or 'default'} ({provider}): {text}")

    raise RuntimeError(
        "Image model could not be used. Tried: " + " | ".join(errors)
    )


def get_chat_candidates():
    candidates = []

    if CHAT_MODEL:
        candidates.append((CHAT_MODEL, CHAT_PROVIDER))

    # If SmolLM2 is not supported by the provider, try a more compatible fallback.
    candidates.append(("katanemo/Arch-Router-1.5B", "hf-inference"))

    # Last resort: try the provider default without forcing a model.
    candidates.append((None, "auto"))

    unique = []
    seen = set()
    for model, provider in candidates:
        key = (model or "", provider)
        if key not in seen:
            seen.add(key)
            unique.append((model, provider))
    return unique


def complete_chat(messages):
    errors = []

    for model, provider in get_chat_candidates():
        client = get_inference_client(provider)

        kwargs = {
            "messages": messages,
            "max_tokens": 120,
            "temperature": 0.7,
        }
        if model:
            kwargs["model"] = model

        try:
            result = client.chat_completion(**kwargs)
            reply = (result.choices[0].message.content or "").strip()
            if reply:
                return reply, model, provider
            errors.append(f"{model or 'default'} ({provider}): empty response")
        except Exception as exc:
            errors.append(f"{model or 'default'} ({provider}): {exc}")

    raise RuntimeError(
        "Chat model could not be used. Tried: " + " | ".join(errors)
    )


@app.route("/")
def index():
    return app.send_static_file("index.html")


@app.route("/test")
def test():
    return jsonify({"status": "Backend is running!"})


@app.route("/paint", methods=["POST"])
def paint():
    try:
        print("[PAINT] Request received.")
        data = request.get_json() or {}
        prompt = (data.get("prompt") or "").strip()
        if not prompt:
            return jsonify({"error": "Prompt cannot be empty."}), 400

        image, model_used, provider_used = generate_image(prompt)
        print(f"[PAINT] Image generated: model={model_used}, provider={provider_used}")

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        image_b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
        return jsonify({"image": image_b64})
    except Exception as exc:
        print(f"[PAINT ERROR] {exc}")
        return jsonify({"error": str(exc)}), 500


@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json() or {}
        history = data.get("history", [])
        message = (data.get("message") or "").strip()
        if not message:
            return jsonify({"error": "Message cannot be empty."}), 400

        system = (
            "You are RoboMunch, a creative AI artist chatbot. "
            "You love art and digital creativity. "
            "Keep replies short (2-4 sentences). "
            "Sometimes suggest painting prompts when asked."
        )

        messages = [{"role": "system", "content": system}]
        for item in history:
            role = item.get("role")
            content = (item.get("content") or "").strip()
            if role in {"user", "assistant"} and content:
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": message})

        reply, model_used, provider_used = complete_chat(messages)
        print(f"[CHAT] Reply received: model={model_used or 'default'}, provider={provider_used}")

        return jsonify({"reply": reply})
    except Exception as exc:
        print(f"[CHAT ERROR] {exc}")
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    print("Starting RoboMunch backend...")
    print("Open in your browser: http://localhost:5000")
    print(f"Image model: {IMAGE_MODEL or 'default'} ({IMAGE_PROVIDER})")
    print(f"Chat model: {CHAT_MODEL} ({CHAT_PROVIDER})")
    app.run(host="0.0.0.0", port=5000, debug=False)
