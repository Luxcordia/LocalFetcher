/**
 * LocalFetcher Chrome Extension — Popup Script
 * Sends the current tab URL to the local FastAPI server.
 */

const API_BASE = "http://127.0.0.1:8081";

document.addEventListener("DOMContentLoaded", () => {
  const urlDisplay = document.getElementById("url-display");
  const formatSelect = document.getElementById("format");
  const sendBtn = document.getElementById("send-btn");
  const statusDiv = document.getElementById("status");

  let currentUrl = "";

  // Get the active tab URL
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs && tabs.length > 0 && tabs[0].url) {
      currentUrl = tabs[0].url;
      urlDisplay.textContent = currentUrl;
    } else {
      urlDisplay.textContent = "Unable to get current tab URL";
      sendBtn.disabled = true;
    }
  });

  sendBtn.addEventListener("click", async () => {
    if (!currentUrl) {
      showStatus("No URL to send", "error");
      return;
    }

    sendBtn.disabled = true;
    sendBtn.textContent = "Sending...";
    showStatus("Connecting to LocalFetcher...", "info");

    try {
      const response = await fetch(`${API_BASE}/api/v1/download`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: currentUrl,
          format_preset: formatSelect.value,
        }),
      });

      const data = await response.json();

      if (response.status === 202) {
        showStatus(
          `Sent! Record #${data.record_id} — download queued.`,
          "success"
        );
      } else {
        const detail = data.detail || JSON.stringify(data);
        showStatus(`Error: ${detail}`, "error");
      }
    } catch (err) {
      showStatus(
        "Could not connect. Make sure LocalFetcher app is running.",
        "error"
      );
    } finally {
      sendBtn.disabled = false;
      sendBtn.textContent = "Send to LocalFetcher";
    }
  });

  function showStatus(message, type) {
    statusDiv.textContent = message;
    statusDiv.className = "status " + type;
  }
});
