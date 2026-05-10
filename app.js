/**
 * RoboMunch - Frontend JS
 * Sends requests to the local Flask backend at localhost:5000.
 */

const BACKEND = "http://localhost:5000";

const promptInput = document.getElementById("promptInput");
const paintBtn = document.getElementById("paintBtn");
const imageOutputBox = document.getElementById("imageOutputBox");
const artStatus = document.getElementById("artStatus");

const chatOutputBox = document.getElementById("chatOutputBox");
const chatInput = document.getElementById("chatInput");
const sendBtn = document.getElementById("sendBtn");
const micBtn = document.getElementById("micBtn");
const chatStatus = document.getElementById("chatStatus");

// Conversation history used as context for the chat model
const chatHistory = [];

// IMAGE GENERATION -> POST /paint
paintBtn.addEventListener("click", generateImage);
promptInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") generateImage();
});

async function generateImage() {
  const prompt = promptInput.value.trim();
  if (!prompt) return;

  setArtStatus('<span class="spinner"></span>Generating image (~20-40s)...');
  paintBtn.disabled = true;
  imageOutputBox.innerHTML = "";
  imageOutputBox.classList.add("loading");

  try {
    const res = await fetch(`${BACKEND}/paint`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt }),
    });

    const data = await res.json();

    if (!res.ok || data.error) {
      setArtStatus("Error: " + (data.error || res.statusText));
      imageOutputBox.innerHTML = '<span class="placeholder-text">Generation failed.</span>';
      return;
    }

    // The backend returns a base64-encoded PNG
    const img = document.createElement("img");
    img.src = `data:image/png;base64,${data.image}`;
    img.alt = prompt;
    imageOutputBox.appendChild(img);
    setArtStatus("Done!");
  } catch (err) {
    console.error(err);
    setArtStatus("Could not reach the backend. Is app.py running?");
    imageOutputBox.innerHTML = '<span class="placeholder-text">Server error.</span>';
  } finally {
    imageOutputBox.classList.remove("loading");
    paintBtn.disabled = false;
  }
}

// CHAT -> POST /chat
sendBtn.addEventListener("click", sendMessage);
chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendMessage();
});

async function sendMessage() {
  const message = chatInput.value.trim();
  if (!message) return;

  appendChatBubble("YOU", message, "you");
  chatHistory.push({ role: "user", content: message });
  chatInput.value = "";

  setChatStatus('<span class="spinner"></span>RoboMunch is thinking...');
  sendBtn.disabled = true;
  micBtn.disabled = true;

  try {
    const res = await fetch(`${BACKEND}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        history: chatHistory.slice(0, -1), // previous messages excluding the latest user input
      }),
    });

    const data = await res.json();

    if (!res.ok || data.error) {
      setChatStatus("Error: " + (data.error || res.statusText));
      return;
    }

    const reply = data.reply || "...";
    chatHistory.push({ role: "assistant", content: reply });
    appendChatBubble("MUNCH", reply, "munch");
    setChatStatus("");
  } catch (err) {
    console.error(err);
    setChatStatus("Could not reach the backend. Is app.py running?");
  } finally {
    sendBtn.disabled = false;
    micBtn.disabled = false;
  }
}

function appendChatBubble(label, text, who) {
  const div = document.createElement("div");
  div.className = "chat-bubble";
  div.innerHTML = `<span class="label ${who}">${label}:</span> ${escapeHtml(text)}`;
  chatOutputBox.appendChild(div);
  chatOutputBox.scrollTop = chatOutputBox.scrollHeight;
}

// SPEECH TO TEXT (Web Speech API - Chrome/Edge)
let recognition = null;

if ("webkitSpeechRecognition" in window || "SpeechRecognition" in window) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SR();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.lang = "en-US";

  recognition.onstart = () => {
    micBtn.classList.add("recording");
    setChatStatus("Listening...");
  };
  recognition.onerror = () => {
    micBtn.classList.remove("recording");
    setChatStatus("Voice input error.");
  };
  recognition.onend = () => {
    micBtn.classList.remove("recording");
    setChatStatus("");
  };
  recognition.onresult = (e) => {
    let transcript = "";
    for (let i = e.resultIndex; i < e.results.length; i += 1) {
      transcript += e.results[i][0].transcript;
    }
    chatInput.value = transcript;
  };

  micBtn.addEventListener("click", () => {
    if (micBtn.classList.contains("recording")) {
      recognition.stop();
    } else {
      recognition.start();
    }
  });
} else {
  micBtn.addEventListener("click", () => setChatStatus("Use Chrome or Edge."));
}

// HELPERS
function setArtStatus(html) {
  artStatus.innerHTML = html;
}

function setChatStatus(html) {
  chatStatus.innerHTML = html;
}

function escapeHtml(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
