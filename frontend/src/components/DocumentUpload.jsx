
import { useEffect, useRef, useState } from "react";

import {
  Upload,
  FileText,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
  RefreshCw
} from "lucide-react";

import { documentAPI, knowledgeAPI } from "../services/api";


export default function DocumentUpload({ businesses = [] }) {
  const activeBusinesses = businesses.filter(
    (business) => business.is_active
  );

  const [businessId, setBusinessId] = useState("");
  const [file, setFile] = useState(null);
  const [sources, setSources] = useState([]);

  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const fileInputRef = useRef(null);

  useEffect(() => {
    if (!businessId && activeBusinesses.length > 0) {
      setBusinessId(activeBusinesses[0].id);
    }
  }, [activeBusinesses, businessId]);


  async function loadSources() {
    if (!businessId) return;

    setLoading(true);

    try {
      const result = await knowledgeAPI.getSources(businessId);

      setSources(
        Array.isArray(result)
          ? result.filter(
              (source) => source.source_type === "document"
            )
          : []
      );
    } catch (err) {
      setError(err.message || "Unable to load documents.");
    } finally {
      setLoading(false);
    }
  }


  useEffect(() => {
    loadSources();
  }, [businessId]);


  function handleFileChange(event) {
    const selectedFile = event.target.files?.[0];

    setError("");
    setSuccess("");

    if (!selectedFile) {
      setFile(null);
      return;
    }

    const extension = selectedFile.name
      .split(".")
      .pop()
      .toLowerCase();

    if (!["pdf", "docx", "txt"].includes(extension)) {
      setError("Only PDF, DOCX and TXT files are supported.");
      event.target.value = "";
      setFile(null);
      return;
    }

    if (selectedFile.size > 10 * 1024 * 1024) {
      setError("Maximum file size is 10 MB.");
      event.target.value = "";
      setFile(null);
      return;
    }

    setFile(selectedFile);
  }


  async function handleUpload(event) {
    event.preventDefault();

    if (!businessId || !file) {
      setError("Select a business and document first.");
      return;
    }

    setUploading(true);
    setError("");
    setSuccess("");

    try {
      const result = await documentAPI.upload(
        businessId,
        file
      );

      setSuccess(
        `${result.original_filename} uploaded successfully. Status: ${result.status}`
      );

      setFile(null);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }

      await loadSources();

    } catch (err) {
      setError(
        err.message || "Document upload failed."
      );
    } finally {
      setUploading(false);
    }
  }


  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6">

      <div className="mb-6 flex items-center gap-3">
        <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600">
          <FileText size={23} />
        </div>

        <div>
          <h2 className="text-lg font-bold text-slate-900">
            Document Upload
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Upload documents to train your business AI assistant.
          </p>
        </div>
      </div>


      {activeBusinesses.length === 0 ? (
        <p className="rounded-xl bg-amber-50 p-4 text-sm text-amber-700">
          Create an active business before uploading documents.
        </p>
      ) : (
        <form onSubmit={handleUpload} className="space-y-5">

          <div>
            <label className="mb-2 block text-sm font-semibold text-slate-700">
              Select Business
            </label>

            <select
              value={businessId}
              onChange={(event) => {
                setBusinessId(event.target.value);
                setSuccess("");
                setError("");
              }}
              className="w-full rounded-xl border border-slate-200 bg-white p-3 text-sm outline-none focus:border-indigo-500"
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
              Choose Document
            </label>

            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt"
              onChange={handleFileChange}
              className="w-full rounded-xl border border-slate-200 p-3 text-sm file:mr-4 file:rounded-lg file:border-0 file:bg-indigo-50 file:px-4 file:py-2 file:font-semibold file:text-indigo-600"
            />

            <p className="mt-2 text-xs text-slate-400">
              Supported formats: PDF, DOCX and TXT. Maximum size: 10 MB.
            </p>
          </div>


          {file && (
            <div className="flex items-center gap-3 rounded-xl border border-indigo-100 bg-indigo-50 p-3">
              <FileText size={20} className="text-indigo-600" />

              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-slate-800">
                  {file.name}
                </p>

                <p className="text-xs text-slate-500">
                  {(file.size / 1024).toFixed(1)} KB
                </p>
              </div>
            </div>
          )}


          {error && (
            <div className="flex items-center gap-2 rounded-xl bg-red-50 p-3 text-sm text-red-700">
              <AlertCircle size={18} />
              {error}
            </div>
          )}

          {success && (
            <div className="flex items-center gap-2 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">
              <CheckCircle2 size={18} />
              {success}
            </div>
          )}


          <button
            type="submit"
            disabled={!file || uploading}
            className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {uploading ? (
              <>
                <LoaderCircle size={18} className="animate-spin" />
                Uploading and processing...
              </>
            ) : (
              <>
                <Upload size={18} />
                Upload Document
              </>
            )}
          </button>

        </form>
      )}


      <div className="mt-8 border-t border-slate-100 pt-5">

        <div className="mb-4 flex items-center justify-between">
          <h3 className="font-bold text-slate-900">
            Uploaded Documents
          </h3>

          <button
            type="button"
            onClick={loadSources}
            disabled={!businessId || loading}
            className="flex items-center gap-2 text-xs font-semibold text-indigo-600"
          >
            <RefreshCw
              size={14}
              className={loading ? "animate-spin" : ""}
            />
            Refresh
          </button>
        </div>


        {sources.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-400">
            No uploaded documents found.
          </p>
        ) : (
          <div className="space-y-3">

            {sources.map((source) => (
              <div
                key={source.id}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 p-3"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <FileText
                    size={19}
                    className="shrink-0 text-indigo-600"
                  />

                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-800">
                      {source.original_filename}
                    </p>

                    <p className="text-xs text-slate-400">
                      {new Date(source.created_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>

                <span
                  className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${
                    source.status === "completed"
                      ? "bg-emerald-50 text-emerald-700"
                      : source.status === "failed"
                        ? "bg-red-50 text-red-700"
                        : "bg-amber-50 text-amber-700"
                  }`}
                >
                  {source.status}
                </span>
              </div>
            ))}

          </div>
        )}

      </div>

    </section>
  );
}
