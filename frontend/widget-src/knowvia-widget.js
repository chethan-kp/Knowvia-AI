
(function () {
  "use strict";

  const script = document.currentScript;

  if (!script) {
    console.error("Knowvia Widget: Unable to identify script element.");
    return;
  }

  const widgetId = script.dataset.widgetId;
  const apiUrl = (
    script.dataset.apiUrl ||
    new URL(script.src, window.location.href).origin
  ).replace(/\/+$/, "");

  if (!widgetId) {
    console.error(
      "Knowvia Widget: Missing data-widget-id attribute."
    );
    return;
  }

  function initializeWidget() {
    // Prevent duplicate initialization.
    if (document.querySelector(
      `[data-knowvia-host="${widgetId}"]`
    )) {
      return;
    }

    // Create isolated widget container.
    const host = document.createElement("div");
    host.dataset.knowviaHost = widgetId;

    const shadow = host.attachShadow({ mode: "open" });

    const style = document.createElement("style");

    style.textContent = `
      * {
        box-sizing: border-box;
      }

      .launcher {
        position: fixed;
        right: 24px;
        bottom: 24px;
        width: 62px;
        height: 62px;
        border: none;
        border-radius: 50%;
        background: #4f46e5;
        color: white;
        font-size: 26px;
        cursor: pointer;
        box-shadow: 0 5px 20px rgba(0,0,0,.2);
        z-index: 2147483000;
      }

      .panel {
        position: fixed;
        right: 24px;
        bottom: 100px;
        width: min(370px, calc(100vw - 32px));
        height: min(550px, calc(100vh - 120px));
        display: none;
        flex-direction: column;
        overflow: hidden;
        background: #fff;
        border-radius: 16px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 12px 40px rgba(0,0,0,.2);
        font-family: Arial, sans-serif;
        z-index: 2147483000;
      }

      .panel.open {
        display: flex;
      }

      .header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 17px;
        color: white;
        background: #4f46e5;
      }

      .header-title {
        font-size: 16px;
        font-weight: 700;
      }

      .header-subtitle {
        margin-top: 4px;
        font-size: 12px;
        opacity: .85;
      }

      .close {
        border: none;
        background: transparent;
        color: white;
        font-size: 23px;
        cursor: pointer;
      }

      .messages {
        flex: 1;
        overflow-y: auto;
        padding: 16px;
        display: flex;
        flex-direction: column;
        gap: 12px;
        background: #f8fafc;
      }

      .message {
        max-width: 85%;
        padding: 11px 13px;
        border-radius: 12px;
        font-size: 13px;
        line-height: 1.6;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }

      .assistant {
        align-self: flex-start;
        background: white;
        color: #1e293b;
        border: 1px solid #e2e8f0;
      }

      .user {
        align-self: flex-end;
        background: #4f46e5;
        color: white;
      }

      .typing {
        color: #64748b;
        font-size: 12px;
      }

      .composer {
        display: flex;
        gap: 8px;
        padding: 12px;
        border-top: 1px solid #e2e8f0;
        background: white;
      }

      .input {
        flex: 1;
        min-width: 0;
        resize: none;
        border: 1px solid #cbd5e1;
        border-radius: 9px;
        padding: 11px;
        outline: none;
        font-family: inherit;
        font-size: 13px;
      }

      .input:focus {
        border-color: #4f46e5;
      }

      .send {
        padding: 0 15px;
        border: none;
        border-radius: 9px;
        background: #4f46e5;
        color: white;
        font-weight: 600;
        cursor: pointer;
      }

      .send:disabled,
      .input:disabled {
        opacity: .6;
        cursor: not-allowed;
      }

      .footer {
        padding: 7px;
        text-align: center;
        color: #94a3b8;
        background: white;
        font-size: 10px;
      }

      @media (max-width: 480px) {
        .launcher {
          right: 16px;
          bottom: 16px;
        }

        .panel {
          right: 8px;
          bottom: 88px;
          width: calc(100vw - 16px);
          height: min(550px, calc(100vh - 105px));
        }
      }
    `;

    const panel = document.createElement("div");
    panel.className = "panel";
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-label", "Knowvia AI Chat");

    panel.innerHTML = `
      <div class="header">
        <div>
          <div class="header-title">Knowvia AI Assistant</div>
          <div class="header-subtitle">Ask us anything</div>
        </div>
        <button class="close" type="button" aria-label="Close chat">
          &times;
        </button>
      </div>

      <div class="messages" aria-live="polite">
        <div class="message assistant">
          Hello! How can I help you today?
        </div>
      </div>

      <form class="composer">
        <textarea
          class="input"
          rows="1"
          maxlength="4000"
          placeholder="Type your message..."
          aria-label="Your message"
          required
        ></textarea>

        <button class="send" type="submit">Send</button>
      </form>

      <div class="footer">Powered by Knowvia AI</div>
    `;

    const launcher = document.createElement("button");
    launcher.className = "launcher";
    launcher.type = "button";
    launcher.textContent = "✦";
    launcher.setAttribute("aria-label", "Open Knowvia chat");

    shadow.append(style, launcher, panel);
    document.body.appendChild(host);

    const closeButton = panel.querySelector(".close");
    const messages = panel.querySelector(".messages");
    const form = panel.querySelector(".composer");
    const input = panel.querySelector(".input");
    const sendButton = panel.querySelector(".send");

    let conversationId = null;
    let sending = false;

    // Keep the same visitor identity across page refreshes.
    function getVisitorId() {
      const storageKey = `knowvia_visitor_${widgetId}`;

      try {
        let visitorId = localStorage.getItem(storageKey);

        if (!visitorId) {
          visitorId = (
            window.crypto?.randomUUID?.() ||
            `visitor-${Date.now()}-${Math.random().toString(36).slice(2)}`
          );

          localStorage.setItem(storageKey, visitorId);
        }

        return visitorId;
      } catch {
        return (
          window.crypto?.randomUUID?.() ||
          `visitor-${Date.now()}`
        );
      }
    }

    const visitorId = getVisitorId();

    function addMessage(text, role) {
      const message = document.createElement("div");

      message.className = `message ${role}`;
      message.textContent = text;

      messages.appendChild(message);
      messages.scrollTop = messages.scrollHeight;

      return message;
    }

    function setLoading(isLoading) {
      sending = isLoading;
      input.disabled = isLoading;
      sendButton.disabled = isLoading;

      sendButton.textContent = isLoading ? "..." : "Send";
    }

    launcher.addEventListener("click", () => {
      panel.classList.add("open");
      launcher.style.display = "none";
      input.focus();
    });

    closeButton.addEventListener("click", () => {
      panel.classList.remove("open");
      launcher.style.display = "block";
    });

    form.addEventListener("submit", async (event) => {
      event.preventDefault();

      if (sending) return;

      const question = input.value.trim();

      if (!question) return;

      addMessage(question, "user");

      input.value = "";
      setLoading(true);

      const typing = addMessage("Thinking...", "assistant");
      typing.classList.add("typing");

      try {
        const response = await fetch(
          `${apiUrl}/public/widgets/${encodeURIComponent(widgetId)}/chat`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify({
              visitor_id: visitorId,
              conversation_id: conversationId,
              question: question
            })
          }
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            data.detail || "Unable to get a response."
          );
        }

        conversationId = data.conversation_id;

        typing.remove();

        addMessage(
          data.answer || "No answer was returned.",
          "assistant"
        );

      } catch (error) {
        console.error("Knowvia Widget Error:", error);

        typing.remove();

        addMessage(
          "Sorry, something went wrong. Please try again.",
          "assistant"
        );

      } finally {
        setLoading(false);
        input.focus();
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded",
      initializeWidget,
      { once: true }
    );
  } else {
    initializeWidget();
  }
})();
