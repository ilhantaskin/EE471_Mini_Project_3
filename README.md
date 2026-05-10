# RoboMunch

Web-based artist chatbot project developed for EE 471 Mini Project #3.

## Project

RoboMunch provides two main features:

- generate images from text prompts
- chat with the bot using typed or spoken messages

## Technologies

- Frontend: HTML, CSS, JavaScript
- Backend: Flask, Flask-CORS
- Image generation: Hugging Face Inference API
- Chat generation: Hugging Face Inference API
- Voice input: Web Speech API

## Models

- Image: `black-forest-labs/FLUX.1-schnell`
- Image reference: `stable-diffusion-v1-5/stable-diffusion-v1-5`
- Chat: `HuggingFaceTB/SmolLM2-360M-Instruct`

## Files

- `app.py`: Flask backend
- `app.js`: frontend logic
- `index.html`: interface
- `style.css`: styling
- `assets/`: icons and images

## Run

```powershell
$env:HF_TOKEN="hf_your_token_here"
python app.py
```

Open:

```text
http://localhost:5000
```
