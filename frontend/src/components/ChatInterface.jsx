
import { useEffect, useState } from "react";
import {
  Bot,
  Send,
  Plus,
  MessageSquare,
  User,
  LoaderCircle,
  AlertCircle,
  ChevronDown,
  Sparkles
} from "lucide-react";

import { conversationAPI } from "../services/api";

export default function ChatInterface({ businesses }) {
  const activeBusinesses = businesses.filter(
    (business) => business.is_active
  );

  const [businessId, setBusinessId] = useState("");
  const [conversations, setConversations] = useState([]);
  const [currentConversation, setCurrentConversation] = useState(null);
  const [messages, setMessages] = useState([]);

  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState("");

  // Select a business when the component loads.
  useEffect(() => {
    if (!businessId && activeBusinesses.length > 0) {
      setBusinessId(activeBusinesses[0].id);
    }
  }, [businesses, businessId]);

  // Load conversations whenever the selected business changes.
  useEffect(() => {
    let cancelled = false;

    async function loadConversations() {
      if (!businessId) {
        setConversations([]);
        setMessages([]);
        setCurrentConversation(null);
        return;
      }

      setLoadingHistory(true);
      setError("");
      setMessages([]);
      setCurrentConversation(null);

      try {
        const result = await conversationAPI.getAll(businessId);

        if (!cancelled) {
          setConversations(result);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Unable to load conversations.");
        }
      } finally {
        if (!cancelled) {
          setLoadingHistory(false);
        }
      }
    }

    loadConversations();

    return () => {
      cancelled = true;
    };
  }, [businessId]);

  // Start a new conversation.
  function handleNewConversation() {
    setCurrentConversation(null);
    setMessages([]);
    setQuestion("");
    setError("");
  }

  // Open an existing conversation.
  async function handleSelectConversation(conversation) {
    setError("");
    setLoadingHistory(true);

    try {
      const result = await conversationAPI.getById(
        businessId,
        conversation.id
      );

      setCurrentConversation(result);
      setMessages(result.messages || []);
    } catch (err) {
      setError(err.message || "Unable to load conversation history.");
    } finally {
      setLoadingHistory(false);
    }
  }

  // Send a question to Knowvia AI.
  async function handleSendMessage(event) {
    event.preventDefault();

    const text = question.trim();

    if (!text || loading || !businessId) return;

    setQuestion("");
    setError("");

    const temporaryMessage = {
      id: `temporary-${Date.now()}`,
      role: "user",
      content: text
    };

    setMessages((previous) => [
      ...previous,
      temporaryMessage
    ]);

    setLoading(true);

    try {
      let conversation = currentConversation;

      // Automatically create a conversation for the first question.
      if (!conversation) {
        conversation = await conversationAPI.create(
          businessId,
          null
        );

        setCurrentConversation(conversation);

        setConversations((previous) => [
          conversation,
          ...previous
        ]);
      }

      // Generate the response and save both messages.
      const result = await conversationAPI.sendMessage(
        businessId,
        conversation.id,
        text
      );

      setCurrentConversation(result);
      setMessages(result.messages || []);

      // Refresh conversation list to show the updated title.
      const updatedConversations =
        await conversationAPI.getAll(businessId);

      setConversations(updatedConversations);

    } catch (err) {
      setMessages((previous) =>
        previous.filter(
          (message) => message.id !== temporaryMessage.id
        )
      );

      setQuestion(text);
      setError(err.message || "Unable to generate an AI response.");
    } finally {
      setLoading(false);
    }
  }

  const selectedBusiness = activeBusinesses.find(
    (business) => business.id === businessId
  );

  return (
    <div className="grid min-h-[650px] grid-cols-1 gap-5 lg:grid-cols-3">

      {/* Conversation sidebar */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">

        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-bold text-slate-900">
              Conversations
            </h2>

            <p className="mt-1 text-xs text-slate-400">
              Your chat history
            </p>
          </div>

          <button
            onClick={handleNewConversation}
            disabled={!businessId || loading}
            className="rounded-lg bg-indigo-600 p-2 text-white hover:bg-indigo-700 disabled:opacity-50"
            title="New conversation"
          >
            <Plus size={19} />
          </button>
        </div>

        {/* Business selection */}
        <div className="mt-5">
          <label className="mb-2 block text-xs font-semibold text-slate-600">
            Select business
          </label>

          <div className="relative">
            <select
              value={businessId}
              onChange={(event) => setBusinessId(event.target.value)}
              disabled={activeBusinesses.length === 0 || loading}
              className="w-full appearance-none rounded-xl border border-slate-200 bg-white px-3 py-3 pr-9 text-sm outline-none focus:border-indigo-500"
            >
              {activeBusinesses.map((business) => (
                <option key={business.id} value={business.id}>
                  {business.name}
                </option>
              ))}
            </select>

            <ChevronDown
              size={17}
              className="pointer-events-none absolute right-3 top-3.5 text-slate-400"
            />
          </div>
        </div>

        <button
          onClick={handleNewConversation}
          disabled={!businessId || loading}
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 py-3 text-sm font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
        >
          <Plus size={17} />
          New Chat
        </button>

        <div className="mt-6">
          <p className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-400">
            Recent chats
          </p>

          {loadingHistory ? (
            <div className="flex items-center gap-2 py-5 text-xs text-slate-400">
              <LoaderCircle size={16} className="animate-spin" />
              Loading conversations...
            </div>
          ) : conversations.length === 0 ? (
            <p className="py-5 text-center text-xs text-slate-400">
              No conversations yet.
            </p>
          ) : (
            <div className="max-h-[360px] space-y-2 overflow-y-auto">
              {conversations.map((conversation) => (
                <button
                  key={conversation.id}
                  onClick={() =>
                    handleSelectConversation(conversation)
                  }
                  disabled={loading}
                  className={`flex w-full items-center gap-3 rounded-xl p-3 text-left transition ${
                    currentConversation?.id === conversation.id
                      ? "bg-indigo-50 text-indigo-700"
                      : "text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  <MessageSquare size={17} className="shrink-0" />

                  <span className="truncate text-xs font-medium">
                    {conversation.title || "New conversation"}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      </section>


      {/* Chat window */}
      <section className="flex min-h-[650px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm lg:col-span-2">

        {/* Chat header */}
        <div className="flex items-center gap-3 border-b border-slate-100 p-5">
          <div className="rounded-xl bg-indigo-100 p-3 text-indigo-600">
            <Bot size={23} />
          </div>

          <div>
            <h2 className="font-bold text-slate-900">
              Knowvia AI Assistant
            </h2>

            <p className="mt-1 text-xs text-slate-400">
              {selectedBusiness
                ? selectedBusiness.name
                : "Select a business to start"}
            </p>
          </div>

          <div className="ml-auto flex items-center gap-2 text-xs text-emerald-600">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            AI Assistant
          </div>
        </div>


        {/* Messages */}
        <div className="flex-1 space-y-5 overflow-y-auto bg-slate-50/60 p-5">

          {messages.length === 0 && !loadingHistory && (
            <div className="flex min-h-[350px] flex-col items-center justify-center text-center">

              <div className="mb-5 rounded-2xl bg-indigo-100 p-5 text-indigo-600">
                <Sparkles size={35} />
              </div>

              <h3 className="text-lg font-bold text-slate-800">
                Ask Knowvia AI anything
              </h3>

              <p className="mt-2 max-w-sm text-sm leading-6 text-slate-500">
                Ask questions about the selected business website.
                I'll find relevant information and generate an answer.
              </p>

            </div>
          )}


          {loadingHistory && (
            <div className="flex items-center justify-center gap-2 py-10 text-sm text-slate-400">
              <LoaderCircle size={18} className="animate-spin" />
              Loading chat history...
            </div>
          )}


          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex items-start gap-3 ${
                message.role === "user"
                  ? "flex-row-reverse"
                  : "flex-row"
              }`}
            >

              <div
                className={`shrink-0 rounded-full p-2 ${
                  message.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "bg-indigo-100 text-indigo-700"
                }`}
              >
                {message.role === "user" ? (
                  <User size={17} />
                ) : (
                  <Bot size={17} />
                )}
              </div>

              <div
                className={`max-w-[85%] whitespace-pre-wrap break-words rounded-2xl px-4 py-3 text-sm leading-6 ${
                  message.role === "user"
                    ? "rounded-tr-sm bg-indigo-600 text-white"
                    : "rounded-tl-sm border border-slate-200 bg-white text-slate-700"
                }`}
              >
                {message.content}
              </div>

            </div>
          ))}


          {loading && (
            <div className="flex items-center gap-3">
              <div className="rounded-full bg-indigo-100 p-2 text-indigo-700">
                <Bot size={17} />
              </div>

              <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500">
                <LoaderCircle size={15} className="animate-spin" />
                Knowvia AI is thinking...
              </div>
            </div>
          )}

        </div>


        {/* Error */}
        {error && (
          <div className="mx-5 mb-2 flex items-center gap-2 rounded-lg bg-red-50 p-3 text-xs text-red-600">
            <AlertCircle size={16} />
            {error}
          </div>
        )}


        {/* Message input */}
        <form
          onSubmit={handleSendMessage}
          className="border-t border-slate-100 bg-white p-4"
        >

          <div className="flex items-end gap-3 rounded-xl border border-slate-200 bg-slate-50 p-2 focus-within:border-indigo-500">

            <textarea
              rows={2}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey
                ) {
                  event.preventDefault();

                  event.currentTarget.form?.requestSubmit();
                }
              }}
              placeholder="Ask a question about this business..."
              disabled={!businessId || loading}
              className="max-h-32 min-h-[44px] flex-1 resize-y bg-transparent px-3 py-2 text-sm outline-none disabled:opacity-50"
            />

            <button
              type="submit"
              disabled={!question.trim() || !businessId || loading}
              className="rounded-xl bg-indigo-600 p-3 text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-40"
              title="Send message"
            >
              <Send size={18} />
            </button>

          </div>

          <p className="mt-2 text-center text-[10px] text-slate-400">
            Knowvia AI generates answers from the selected business knowledge base.
          </p>

        </form>

      </section>

    </div>
  );
}
