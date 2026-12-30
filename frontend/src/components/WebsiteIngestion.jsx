
import { useEffect, useState } from "react";
import {
  Globe,
  Plus,
  LoaderCircle,
  CheckCircle2,
  AlertCircle,
  Database,
  Play,
  RefreshCw
} from "lucide-react";

import { knowledgeAPI } from "../services/api";

export default function WebsiteIngestion({ businesses }) {
  const [businessId, setBusinessId] = useState("");
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [sources, setSources] = useState([]);

  const [loading, setLoading] = useState(false);
  const [loadingSources, setLoadingSources] = useState(false);
  const [processingIds, setProcessingIds] = useState([]);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const activeBusinesses = businesses.filter(
    (business) => business.is_active
  );

  useEffect(() => {
    if (!businessId && activeBusinesses.length > 0) {
      setBusinessId(activeBusinesses[0].id);
    }
  }, [businesses, businessId]);

  // Load sources for the selected business.
  async function loadSources() {
    if (!businessId) {
      setSources([]);
      return;
    }

    setLoadingSources(true);

    try {
      const result = await knowledgeAPI.getSources(businessId);
      setSources(result);
    } catch (err) {
      setError(err.message || "Unable to load knowledge sources.");
    } finally {
      setLoadingSources(false);
    }
  }

  useEffect(() => {
    let cancelled = false;

    async function fetchSources() {
      if (!businessId) {
        setSources([]);
        return;
      }

      setLoadingSources(true);
      setError("");

      try {
        const result = await knowledgeAPI.getSources(businessId);

        if (!cancelled) {
          setSources(result);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Unable to load knowledge sources.");
        }
      } finally {
        if (!cancelled) {
          setLoadingSources(false);
        }
      }
    }

    fetchSources();

    return () => {
      cancelled = true;
    };
  }, [businessId]);

  // Register a website.
  async function handleAddWebsite(event) {
    event.preventDefault();

    setError("");
    setSuccess("");

    if (!businessId) {
      setError("Please select an active business.");
      return;
    }

    const url = websiteUrl.trim();

    try {
      const parsedUrl = new URL(url);

      if (!["http:", "https:"].includes(parsedUrl.protocol)) {
        throw new Error("Only HTTP and HTTPS URLs are allowed.");
      }
    } catch {
      setError("Enter a valid website URL starting with https://.");
      return;
    }

    setLoading(true);

    try {
      const newSource = await knowledgeAPI.addWebsite(
        businessId,
        url
      );

      setSources((previous) => [newSource, ...previous]);
      setWebsiteUrl("");

      setSuccess("Website added successfully. It is ready for processing.");
    } catch (err) {
      setError(err.message || "Unable to add website.");
    } finally {
      setLoading(false);
    }
  }

  // Process a registered website.
  async function handleProcessWebsite(sourceId) {
    setError("");
    setSuccess("");

    setProcessingIds((previous) => [...previous, sourceId]);

    setSources((previous) =>
      previous.map((source) =>
        source.id === sourceId
          ? { ...source, status: "processing" }
          : source
      )
    );

    try {
      const result = await knowledgeAPI.processSource(
        businessId,
        sourceId
      );

      setSources((previous) =>
        previous.map((source) =>
          source.id === sourceId
            ? { ...source, ...result }
            : source
        )
      );

      if (result.status === "failed") {
        setError(result.error_message || "Website processing failed.");
      } else {
        setSuccess("Website processed successfully. AI knowledge is ready.");
        await loadSources();
      }
    } catch (err) {
      setError(err.message || "Unable to process website.");

      // Restore the displayed status so the user can retry.
      await loadSources();
    } finally {
      setProcessingIds((previous) =>
        previous.filter((id) => id !== sourceId)
      );
    }
  }

  return (
    <div className="space-y-6">

      {/* Add Website */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

        <div className="mb-5 flex items-center gap-3">
          <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600">
            <Globe size={22} />
          </div>

          <div>
            <h2 className="text-lg font-bold text-slate-900">
              Add Website
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Connect your website to your AI knowledge base.
            </p>
          </div>
        </div>

        {activeBusinesses.length === 0 ? (
          <div className="rounded-xl bg-amber-50 p-4 text-sm text-amber-700">
            You need at least one active business before adding a website.
          </div>
        ) : (
          <form onSubmit={handleAddWebsite} className="space-y-5">

            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Select Business
              </label>

              <select
                required
                value={businessId}
                onChange={(event) => setBusinessId(event.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
              >
                {activeBusinesses.map((business) => (
                  <option key={business.id} value={business.id}>
                    {business.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Website URL
              </label>

              <div className="flex items-center gap-3 rounded-xl border border-slate-200 px-4 py-3 focus-within:border-indigo-500">
                <Globe size={18} className="shrink-0 text-slate-400" />

                <input
                  type="url"
                  required
                  value={websiteUrl}
                  onChange={(event) => setWebsiteUrl(event.target.value)}
                  placeholder="https://yourbusiness.com"
                  className="w-full text-sm outline-none"
                />
              </div>

              <p className="mt-2 text-xs text-slate-400">
                Enter a publicly accessible website URL.
              </p>
            </div>

            {error && (
              <div className="flex items-center gap-2 rounded-xl bg-red-50 p-3 text-sm text-red-600">
                <AlertCircle size={17} />
                {error}
              </div>
            )}

            {success && (
              <div className="flex items-center gap-2 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">
                <CheckCircle2 size={17} />
                {success}
              </div>
            )}

            <button
              type="submit"
              disabled={loading || !businessId}
              className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {loading ? (
                <>
                  <LoaderCircle size={17} className="animate-spin" />
                  Adding website...
                </>
              ) : (
                <>
                  <Plus size={17} />
                  Add Website
                </>
              )}
            </button>

          </form>
        )}
      </section>

      {/* Connected Sources */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

        <div className="mb-5 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Database size={21} className="text-indigo-600" />

            <div>
              <h2 className="font-bold text-slate-900">
                Connected Knowledge Sources
              </h2>
              <p className="mt-1 text-xs text-slate-400">
                Registered websites for the selected business.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={loadSources}
            disabled={loadingSources}
            className="rounded-lg border border-slate-200 p-2 text-slate-500 hover:bg-slate-50"
            title="Refresh sources"
          >
            <RefreshCw
              size={17}
              className={loadingSources ? "animate-spin" : ""}
            />
          </button>
        </div>

        {loadingSources ? (
          <div className="flex items-center gap-2 py-6 text-sm text-slate-400">
            <LoaderCircle size={17} className="animate-spin" />
            Loading sources...
          </div>
        ) : sources.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-400">
            No knowledge sources added yet.
          </p>
        ) : (
          <div className="space-y-3">

            {sources.map((source) => {
              const isProcessing = processingIds.includes(source.id);
              const isCompleted = source.status === "completed";

              return (
                <div
                  key={source.id}
                  className="flex flex-col gap-4 rounded-xl border border-slate-100 p-4 sm:flex-row sm:items-center"
                >

                  <div className="flex min-w-0 flex-1 items-center gap-3">
                    <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600">
                      <Globe size={18} />
                    </div>

                    <div className="min-w-0">
                      <p className="break-all text-sm font-semibold text-slate-800">
                        {source.source_url || source.original_filename}
                      </p>

                      <p className="mt-1 text-xs text-slate-400">
                        {source.source_type}
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">

                    <span
                      className={`rounded-full px-3 py-1 text-xs font-semibold ${
                        isCompleted
                          ? "bg-emerald-50 text-emerald-700"
                          : source.status === "failed"
                            ? "bg-red-50 text-red-700"
                            : source.status === "processing"
                              ? "bg-blue-50 text-blue-700"
                              : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {source.status}
                    </span>

                    {!isCompleted && (
                      <button
                        type="button"
                        disabled={isProcessing}
                        onClick={() => handleProcessWebsite(source.id)}
                        className="flex items-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {isProcessing ? (
                          <>
                            <LoaderCircle size={15} className="animate-spin" />
                            Processing...
                          </>
                        ) : (
                          <>
                            <Play size={15} />
                            Process website
                          </>
                        )}
                      </button>
                    )}

                  </div>
                </div>
              );
            })}

          </div>
        )}
      </section>
    </div>
  );
}
