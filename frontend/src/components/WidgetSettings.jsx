
import { useEffect, useMemo, useState } from "react";
import {
  Bot,
  Globe,
  Copy,
  Save,
  Power,
  Code2,
  LoaderCircle,
  CheckCircle2,
  AlertCircle,
  RefreshCw
} from "lucide-react";

import { widgetAPI, API_BASE_URL } from "../services/api";


export default function WidgetSettings({ businesses = [] }) {
  const activeBusinesses = useMemo(
    () => businesses.filter((business) => business.is_active),
    [businesses]
  );

  const [selectedBusinessId, setSelectedBusinessId] = useState("");
  const [widget, setWidget] = useState(null);
  const [domainsText, setDomainsText] = useState("");

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [copied, setCopied] = useState(false);

  // Select the first active business.
  useEffect(() => {
    if (!selectedBusinessId && activeBusinesses.length > 0) {
      setSelectedBusinessId(activeBusinesses[0].id);
    }
  }, [activeBusinesses, selectedBusinessId]);


  // Load widget configuration for the selected business.
  async function loadWidget() {
    if (!selectedBusinessId) {
      setWidget(null);
      return;
    }

    setLoading(true);
    setError("");
    setSuccess("");

    try {
      const data = await widgetAPI.get(selectedBusinessId);

      setWidget(data);
      setDomainsText(
        (data.allowed_domains || []).join("\n")
      );
    } catch (err) {
      if (err.status === 404) {
        setWidget(null);
        setDomainsText("");
      } else {
        setError(
          err.message || "Unable to load widget configuration."
        );
      }
    } finally {
      setLoading(false);
    }
  }


  useEffect(() => {
    loadWidget();
  }, [selectedBusinessId]);


  function getDomains() {
    return [
      ...new Set(
        domainsText
          .split(/[\n,]+/)
          .map((domain) => domain.trim().toLowerCase())
          .filter(Boolean)
      )
    ];
  }


  // Create or update widget configuration.
  async function handleSave(event) {
    event.preventDefault();

    if (!selectedBusinessId) {
      setError("Please select a business.");
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");
    setCopied(false);

    try {
      const domains = getDomains();

      const result = widget
        ? await widgetAPI.update(selectedBusinessId, {
            allowed_domains: domains
          })
        : await widgetAPI.create(selectedBusinessId, domains);

      setWidget(result);
      setDomainsText(
        (result.allowed_domains || []).join("\n")
      );

      setSuccess(
        widget
          ? "Widget settings updated successfully."
          : "Chatbot widget created successfully."
      );
    } catch (err) {
      setError(
        err.message || "Unable to save widget settings."
      );
    } finally {
      setSaving(false);
    }
  }


  // Activate or deactivate the widget.
  async function handleToggle() {
    if (!widget) return;

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      const result = await widgetAPI.update(
        selectedBusinessId,
        {
          is_active: !widget.is_active
        }
      );

      setWidget(result);

      setSuccess(
        result.is_active
          ? "Chatbot widget activated."
          : "Chatbot widget deactivated."
      );
    } catch (err) {
      setError(
        err.message || "Unable to update widget status."
      );
    } finally {
      setSaving(false);
    }
  }


  // Generate installation code.
  const embedCode = widget
    ? `<script
  src="${API_BASE_URL}/widget.js"
  data-widget-id="${widget.id}"
  defer
></script>`
    : "";


  async function handleCopy() {
    if (!embedCode) return;

    try {
      await navigator.clipboard.writeText(embedCode);
      setCopied(true);
      setSuccess("Installation code copied successfully.");

      setTimeout(() => setCopied(false), 2500);
    } catch {
      setError(
        "Unable to copy automatically. Select and copy the code manually."
      );
    }
  }


  const selectedBusiness = activeBusinesses.find(
    (business) => business.id === selectedBusinessId
  );


  return (
    <div className="space-y-6">

      {/* PAGE INTRO */}
      <section>
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-indigo-100 p-3 text-indigo-600">
            <Bot size={24} />
          </div>

          <div>
            <h2 className="text-xl font-bold text-slate-900">
              Chatbot Widget
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Manage your website chatbot and installation code.
            </p>
          </div>
        </div>
      </section>


      {/* BUSINESS SELECTION */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5">

        <label className="mb-2 block text-sm font-semibold text-slate-700">
          Select Business
        </label>

        <select
          value={selectedBusinessId}
          onChange={(event) => {
            setSelectedBusinessId(event.target.value);
            setWidget(null);
            setDomainsText("");
          }}
          className="w-full rounded-xl border border-slate-200 bg-white p-3 text-sm outline-none focus:border-indigo-500"
        >
          <option value="">Choose a business</option>

          {activeBusinesses.map((business) => (
            <option key={business.id} value={business.id}>
              {business.name}
            </option>
          ))}
        </select>

        {selectedBusiness && (
          <p className="mt-2 text-xs text-slate-400">
            Website: {selectedBusiness.website_url || "Not specified"}
          </p>
        )}

      </section>


      {activeBusinesses.length === 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-700">
          Create an active business before configuring a chatbot.
        </div>
      )}


      {loading && (
        <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
          <LoaderCircle size={19} className="animate-spin" />
          Loading widget configuration...
        </div>
      )}


      {!loading && selectedBusinessId && (
        <>

          {/* ERROR AND SUCCESS */}
          {error && (
            <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <AlertCircle size={18} />
              {error}
            </div>
          )}

          {success && (
            <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700">
              <CheckCircle2 size={18} />
              {success}
            </div>
          )}


          {/* WIDGET STATUS */}
          <section className="rounded-2xl border border-slate-200 bg-white p-5">

            <div className="flex flex-wrap items-center justify-between gap-4">

              <div>
                <h3 className="font-bold text-slate-900">
                  Widget Status
                </h3>

                <p className="mt-1 text-sm text-slate-500">
                  {widget
                    ? widget.is_active
                      ? "Your chatbot widget is active."
                      : "Your chatbot widget is currently inactive."
                    : "No widget has been created for this business yet."}
                </p>
              </div>

              {widget && (
                <button
                  type="button"
                  onClick={handleToggle}
                  disabled={saving}
                  className={`flex items-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold disabled:opacity-50 ${
                    widget.is_active
                      ? "bg-red-50 text-red-600 hover:bg-red-100"
                      : "bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
                  }`}
                >
                  <Power size={16} />
                  {widget.is_active ? "Deactivate" : "Activate"}
                </button>
              )}

            </div>

            {widget && (
              <div className="mt-5 grid gap-4 border-t border-slate-100 pt-5 sm:grid-cols-2">

                <div>
                  <p className="text-xs text-slate-400">
                    Widget ID
                  </p>

                  <p className="mt-1 break-all font-mono text-xs text-slate-700">
                    {widget.id}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-400">
                    Created
                  </p>

                  <p className="mt-1 text-sm text-slate-700">
                    {new Date(widget.created_at).toLocaleString()}
                  </p>
                </div>

              </div>
            )}

          </section>


          {/* DOMAIN SETTINGS */}
          <section className="rounded-2xl border border-slate-200 bg-white p-5">

            <div className="mb-5 flex items-center gap-3">
              <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
                <Globe size={20} />
              </div>

              <div>
                <h3 className="font-bold text-slate-900">
                  Allowed Website Domains
                </h3>

                <p className="mt-1 text-xs text-slate-500">
                  Specify which websites can use this chatbot.
                </p>
              </div>
            </div>


            <form onSubmit={handleSave} className="space-y-4">

              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  Website domains
                </label>

                <textarea
                  value={domainsText}
                  onChange={(event) =>
                    setDomainsText(event.target.value)
                  }
                  rows={4}
                  placeholder={"example.com\nwww.example.com\nlocalhost"}
                  className="w-full rounded-xl border border-slate-200 p-3 text-sm outline-none focus:border-indigo-500"
                />

                <p className="mt-2 text-xs leading-5 text-slate-400">
                  Enter one hostname per line. Do not include https:// or page paths.
                  For local development, use localhost.
                </p>
              </div>


              <button
                type="submit"
                disabled={saving || !selectedBusinessId}
                className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                {saving ? (
                  <LoaderCircle size={17} className="animate-spin" />
                ) : (
                  <Save size={17} />
                )}

                {widget ? "Save Widget Settings" : "Create Widget"}
              </button>

            </form>

          </section>


          {/* EMBED CODE */}
          {widget && (
            <section className="rounded-2xl border border-slate-200 bg-white p-5">

              <div className="mb-4 flex items-center gap-3">
                <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
                  <Code2 size={20} />
                </div>

                <div>
                  <h3 className="font-bold text-slate-900">
                    Website Installation Code
                  </h3>

                  <p className="mt-1 text-xs text-slate-500">
                    Copy and add this code to your website HTML.
                  </p>
                </div>
              </div>


              <div className="overflow-x-auto rounded-xl bg-slate-950 p-4">
                <pre className="whitespace-pre-wrap break-all text-xs leading-6 text-emerald-300">
                  {embedCode}
                </pre>
              </div>


              <button
                type="button"
                onClick={handleCopy}
                disabled={!widget.is_active}
                className="mt-4 flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {copied ? (
                  <CheckCircle2 size={17} />
                ) : (
                  <Copy size={17} />
                )}

                {copied ? "Copied" : "Copy Installation Code"}
              </button>

              {!widget.is_active && (
                <p className="mt-3 text-xs text-amber-600">
                  Activate the widget before installing it on your website.
                </p>
              )}

            </section>
          )}

        </>
      )}

      <div className="flex justify-end">
        <button
          type="button"
          onClick={loadWidget}
          disabled={!selectedBusinessId || loading}
          className="flex items-center gap-2 text-xs font-semibold text-slate-500 hover:text-indigo-600 disabled:opacity-50"
        >
          <RefreshCw size={14} />
          Refresh widget settings
        </button>
      </div>

    </div>
  );
}
