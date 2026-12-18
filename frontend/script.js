
const API_URL = "http://127.0.0.1:8000/chat";

const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const chatMessages = document.getElementById("chatMessages");
const sendButton = document.getElementById("sendButton");

// Display a message in the chat
function addMessage(text, sender) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${sender}`;

    const bubble = document.createElement("div");
    bubble.className = "bubble";

    // textContent prevents HTML injection
    bubble.textContent = text;

    messageDiv.appendChild(bubble);
    chatMessages.appendChild(messageDiv);

    chatMessages.scrollTop = chatMessages.scrollHeight;

    return messageDiv;
}

// Send customer message to FastAPI
async function sendMessage(message) {
    if (!message.trim()) return;

    addMessage(message, "user");

    messageInput.value = "";
    sendButton.disabled = true;
    sendButton.textContent = "Sending...";

    const loadingMessage = addMessage(
        "AI is thinking...",
        "bot"
    );

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Server request failed"
            );
        }

        loadingMessage.remove();

        const aiReply =
            data.ai_response ||
            data.ai_reply ||
            data.response ||
            "Sorry, no response received.";

        addMessage(aiReply, "bot");

    } catch (error) {
        loadingMessage.remove();

        addMessage(
            "Connection error: " + error.message +
            "\nPlease check that the FastAPI server is running.",
            "bot"
        );

    } finally {
        sendButton.disabled = false;
        sendButton.textContent = "Send";
        messageInput.focus();
    }
}

// Submit chat form
chatForm.addEventListener("submit", function(event) {
    event.preventDefault();

    const message = messageInput.value.trim();

    if (message) {
        sendMessage(message);
    }
});

// Suggested questions
function sendSuggestion(message) {
    sendMessage(message);
}
