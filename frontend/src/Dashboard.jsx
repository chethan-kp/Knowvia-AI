import ChatInterface from "./components/ChatInterface";
import WebsiteIngestion from "./components/WebsiteIngestion";
import WidgetSettings from "./components/WidgetSettings";
import DocumentUpload from "./components/DocumentUpload";
import AnalyticsDashboard from "./components/AnalyticsDashboard";
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  Building2,
  Database,
  MessageSquare,
  BarChart3,
  Settings,
  Search,
  Plus,
  Globe,
  FileText,
  Sparkles,
  Menu,
  X,
  Bot,
  ArrowUpRight,
  Clock3,
  CheckCircle2,
  AlertCircle,
  LoaderCircle
} from "lucide-react";

import BackendStatus from "./components/BackendStatus";
import { api, businessAPI } from "./services/api";


const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Businesses", icon: Building2 },
  { name: "Knowledge Base", icon: Database },
  { name: "Conversations", icon: MessageSquare },
  { name: "Chatbot Widget", icon: Bot },
  { name: "Analytics", icon: BarChart3 },
  { name: "Settings", icon: Settings }
];


function formatDate(value) {
  if (!value) return "Unknown";

  return new Date(value).toLocaleDateString();
}


export default function Dashboard() {
  const [activePage, setActivePage] = useState("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Backend data
  const [businesses, setBusinesses] = useState([]);
  const [sources, setSources] = useState([]);
  const [conversations, setConversations] = useState([]);

  // Loading and error states
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Search
  const [search, setSearch] = useState("");

  // Add Business form
  const [showBusinessForm, setShowBusinessForm] = useState(false);

  const [businessForm, setBusinessForm] = useState({
    name: "",
    website_url: ""
  });

  const [savingBusiness, setSavingBusiness] = useState(false);
  const [businessError, setBusinessError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");


  // Load dashboard data from FastAPI
  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const businessData = await businessAPI.getAll();

      if (!Array.isArray(businessData)) {
        throw new Error("Invalid business API response.");
      }

      const results = await Promise.all(
        businessData.map(async (business) => {
          const [sourceResult, conversationResult] =
            await Promise.allSettled([
              api.get(
                `/businesses/${business.id}/knowledge-sources/`
              ),
              api.get(
                `/businesses/${business.id}/conversations/`
              )
            ]);

          const businessSources =
            sourceResult.status === "fulfilled" &&
            Array.isArray(sourceResult.value)
              ? sourceResult.value
              : [];

          const businessConversations =
            conversationResult.status === "fulfilled" &&
            Array.isArray(conversationResult.value)
              ? conversationResult.value
              : [];

          return {
            business,
            sources: businessSources,
            conversations: businessConversations
          };
        })
      );

      setBusinesses(businessData);

      setSources(
        results.flatMap((item) =>
          item.sources.map((source) => ({
            ...source,
            business_name: item.business.name,
            business_id: item.business.id
          }))
        )
      );

      setConversations(
        results.flatMap((item) =>
          item.conversations.map((conversation) => ({
            ...conversation,
            business_name: item.business.name
          }))
        )
      );

    } catch (err) {
      setError(err.message || "Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }


  useEffect(() => {
    loadDashboard();
  }, []);


  // Create a new business through FastAPI
  async function handleCreateBusiness(event) {
    event.preventDefault();

    setBusinessError("");
    setSuccessMessage("");

    const name = businessForm.name.trim();
    const websiteUrl = businessForm.website_url.trim();

    if (!name) {
      setBusinessError("Business name is required.");
      return;
    }

    setSavingBusiness(true);

    try {
      const payload = {
        name: name
      };

      if (websiteUrl) {
        payload.website_url = websiteUrl;
      }

      const createdBusiness = await businessAPI.create(payload);

      // Update the dashboard without refreshing the page.
      setBusinesses((previous) => [
        createdBusiness,
        ...previous
      ]);

      setBusinessForm({
        name: "",
        website_url: ""
      });

      setShowBusinessForm(false);

      setSuccessMessage(
        `${createdBusiness.name} created successfully!`
      );

    } catch (err) {
      setBusinessError(
        err.message || "Unable to create business."
      );
    } finally {
      setSavingBusiness(false);
    }
  }


  // Dashboard statistics from actual backend records
  const activeBusinesses = businesses.filter(
    (business) => business.is_active
  ).length;

  const inactiveBusinesses = businesses.length - activeBusinesses;

  const completedSources = sources.filter(
    (source) => source.status === "completed"
  ).length;

  const metrics = [
    {
      title: "Total businesses",
      value: businesses.length,
      icon: Building2,
      description: `${activeBusinesses} active, ${inactiveBusinesses} inactive`
    },
    {
      title: "Knowledge sources",
      value: sources.length,
      icon: Database,
      description: "Websites and documents"
    },
    {
      title: "Conversations",
      value: conversations.length,
      icon: MessageSquare,
      description: "Saved chat sessions"
    },
    {
      title: "Processed sources",
      value: completedSources,
      icon: Bot,
      description: "Successfully processed"
    }
  ];


  // Search knowledge sources
  const filteredSources = sources.filter((source) => {
    const searchableText = [
      source.source_url,
      source.original_filename,
      source.business_name
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();

    return searchableText.includes(search.toLowerCase());
  });


  // Search businesses
  const filteredBusinesses = businesses.filter((business) =>
    [
      business.name,
      business.website_url
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase()
      .includes(search.toLowerCase())
  );


  // Search conversations
  const filteredConversations = conversations.filter((conversation) =>
    [
      conversation.title,
      conversation.business_name
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase()
      .includes(search.toLowerCase())
  );


  return (
    <div className="min-h-screen bg-[#f7f8fc] text-slate-800">

      {/* SIDEBAR */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-[#111827] text-white transition-transform duration-300 lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-20 items-center justify-between border-b border-white/10 px-6">

          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-500">
              <Sparkles size={22} />
            </div>

            <div>
              <h1 className="text-lg font-bold">
                Knowvia <span className="text-indigo-400">AI</span>
              </h1>

              <p className="text-[10px] tracking-[2px] text-slate-400">
                KNOWLEDGE INTELLIGENCE
              </p>
            </div>
          </div>

          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden"
          >
            <X size={20} />
          </button>
        </div>


        <div className="px-4 py-7">
          <p className="mb-4 px-3 text-[10px] font-bold uppercase tracking-[2px] text-slate-500">
            Workspace
          </p>

          <nav className="space-y-1">
            {navigation.map((item) => {
              const Icon = item.icon;

              return (
                <button
                  key={item.name}
                  onClick={() => {
                    setActivePage(item.name);
                    setSidebarOpen(false);
                    setSearch("");
                  }}
                  className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition ${
                    activePage === item.name
                      ? "bg-indigo-500 text-white"
                      : "text-slate-400 hover:bg-white/5 hover:text-white"
                  }`}
                >
                  <Icon size={19} />
                  {item.name}
                </button>
              );
            })}
          </nav>
        </div>


        <div className="mx-4 mt-auto mb-5 rounded-2xl border border-white/10 bg-white/5 p-4">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles size={16} className="text-indigo-400" />

            <span className="text-xs font-semibold">
              Knowvia AI Engine
            </span>
          </div>

          <p className="text-xs leading-5 text-slate-400">
            Your knowledge engine powers intelligent conversations.
          </p>

          <div className="mt-3 flex items-center gap-2 text-xs text-emerald-400">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Development mode
          </div>
        </div>

      </aside>


      {/* MAIN CONTENT */}
      <div className="min-h-screen lg:ml-64">

        {/* HEADER */}
        <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-slate-200 bg-white/90 px-5 backdrop-blur md:px-8">

          <div className="flex items-center gap-3">

            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 hover:bg-slate-100 lg:hidden"
            >
              <Menu size={22} />
            </button>

            <div>
              <h2 className="text-lg font-bold">
                {activePage}
              </h2>

              <p className="text-xs text-slate-400">
                Knowvia AI / {activePage}
              </p>
            </div>

          </div>


          <div className="flex items-center gap-3">

            <div className="hidden items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 md:flex">
              <Search size={16} className="text-slate-400" />

              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search sources..."
                className="w-36 bg-transparent text-xs outline-none"
              />
            </div>

            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-indigo-100 text-xs font-bold text-indigo-700">
              AI
            </div>

          </div>
        </header>


        <main className="mx-auto max-w-[1500px] space-y-7 p-5 md:p-8">

          <BackendStatus />


          {/* ERROR MESSAGE */}
          {error && (
            <div className="flex items-center gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <AlertCircle size={19} />
              {error}

              <button
                onClick={loadDashboard}
                className="ml-auto font-semibold underline"
              >
                Retry
              </button>
            </div>
          )}


          {/* SUCCESS MESSAGE */}
          {successMessage && (
            <div className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700">
              <CheckCircle2 size={19} />
              {successMessage}

              <button
                onClick={() => setSuccessMessage("")}
                className="ml-auto"
              >
                <X size={17} />
              </button>
            </div>
          )}


          {/* OVERVIEW PAGE */}
          {activePage === "Overview" && (
            <>

              <section className="flex flex-col justify-between gap-5 md:flex-row md:items-center">

                <div>
                  <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-indigo-600">
                    <Sparkles size={14} />
                    YOUR AI WORKSPACE
                  </div>

                  <h1 className="text-2xl font-bold text-slate-900 md:text-3xl">
                    Welcome to Knowvia AI
                  </h1>

                  <p className="mt-2 text-sm text-slate-500">
                    Your actual businesses and knowledge workspace.
                  </p>
                </div>


                <button
                  onClick={() => {
                    setActivePage("Businesses");
                    setShowBusinessForm(true);
                  }}
                  className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-200 transition hover:bg-indigo-700"
                >
                  <Plus size={18} />
                  Add business
                </button>

              </section>


              {/* METRICS */}
              <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

                {metrics.map((metric) => {
                  const Icon = metric.icon;

                  return (
                    <div
                      key={metric.title}
                      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-1 hover:shadow-md"
                    >

                      <div className="flex items-center justify-between">
                        <p className="text-sm font-medium text-slate-500">
                          {metric.title}
                        </p>

                        <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
                          <Icon size={19} />
                        </div>
                      </div>


                      <h3 className="mt-5 text-3xl font-bold text-slate-900">
                        {loading ? "..." : metric.value}
                      </h3>

                      <p className="mt-2 text-xs text-slate-400">
                        {metric.description}
                      </p>

                    </div>
                  );
                })}

              </section>


              {/* RECENT KNOWLEDGE SOURCES */}
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">

                <div className="mb-5 flex items-center justify-between">

                  <div>
                    <h3 className="font-bold text-slate-900">
                      Recent knowledge sources
                    </h3>

                    <p className="mt-1 text-xs text-slate-400">
                      Retrieved directly from your backend
                    </p>
                  </div>

                  <button
                    onClick={() => setActivePage("Knowledge Base")}
                    className="text-xs font-semibold text-indigo-600"
                  >
                    View all
                  </button>

                </div>


                {loading ? (
                  <div className="flex items-center justify-center gap-2 py-8 text-sm text-slate-400">
                    <LoaderCircle size={18} className="animate-spin" />
                    Loading knowledge sources...
                  </div>

                ) : filteredSources.length === 0 ? (
                  <p className="py-8 text-center text-sm text-slate-400">
                    No knowledge sources found.
                  </p>

                ) : (

                  <div className="space-y-3">

                    {filteredSources.slice(0, 5).map((source) => (

                      <div
                        key={source.id}
                        className="flex items-center gap-3 rounded-xl border border-slate-100 p-3 transition hover:bg-slate-50"
                      >

                        <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600">
                          {source.source_type === "website" ? (
                            <Globe size={19} />
                          ) : (
                            <FileText size={19} />
                          )}
                        </div>


                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-semibold text-slate-800">
                            {source.source_url ||
                              source.original_filename ||
                              "Untitled source"}
                          </p>

                          <p className="mt-1 text-xs text-slate-400">
                            {source.business_name} · {source.source_type}
                          </p>
                        </div>


                        <span
                          className={`rounded-full px-2.5 py-1 text-[10px] font-semibold ${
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

              </section>

            </>
          )}


          {/* BUSINESSES PAGE */}
          {activePage === "Businesses" && (
            <section className="rounded-2xl border border-slate-200 bg-white p-6">

              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">

                <div>
                  <h2 className="text-lg font-bold text-slate-900">
                    Your businesses
                  </h2>

                  <p className="mt-1 text-sm text-slate-500">
                    Manage your registered businesses.
                  </p>
                </div>


                <button
                  onClick={() => {
                    setShowBusinessForm(!showBusinessForm);
                    setBusinessError("");
                  }}
                  className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  {showBusinessForm ? (
                    <X size={17} />
                  ) : (
                    <Plus size={17} />
                  )}

                  {showBusinessForm ? "Cancel" : "Add business"}
                </button>

              </div>


              {/* ADD BUSINESS FORM */}
              {showBusinessForm && (

                <form
                  onSubmit={handleCreateBusiness}
                  className="mt-6 space-y-4 rounded-xl border border-slate-200 bg-slate-50 p-5"
                >

                  <h3 className="font-bold text-slate-800">
                    Create a new business
                  </h3>


                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Business name *
                    </label>

                    <input
                      type="text"
                      required
                      minLength={2}
                      maxLength={100}
                      value={businessForm.name}
                      onChange={(event) =>
                        setBusinessForm((previous) => ({
                          ...previous,
                          name: event.target.value
                        }))
                      }
                      placeholder="Enter business name"
                      className="w-full rounded-lg border border-slate-200 bg-white p-3 text-sm outline-none focus:border-indigo-500"
                    />
                  </div>


                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Website URL (optional)
                    </label>

                    <input
                      type="url"
                      value={businessForm.website_url}
                      onChange={(event) =>
                        setBusinessForm((previous) => ({
                          ...previous,
                          website_url: event.target.value
                        }))
                      }
                      placeholder="https://example.com"
                      className="w-full rounded-lg border border-slate-200 bg-white p-3 text-sm outline-none focus:border-indigo-500"
                    />
                  </div>


                  {businessError && (
                    <div className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
                      {businessError}
                    </div>
                  )}


                  <button
                    type="submit"
                    disabled={savingBusiness}
                    className="flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {savingBusiness ? (
                      <>
                        <LoaderCircle size={17} className="animate-spin" />
                        Creating business...
                      </>
                    ) : (
                      <>
                        <Plus size={17} />
                        Create business
                      </>
                    )}
                  </button>

                </form>
              )}


              {/* BUSINESS LIST */}
              <div className="mt-6 space-y-3">

                {loading ? (
                  <p className="py-6 text-center text-sm text-slate-400">
                    Loading businesses...
                  </p>

                ) : filteredBusinesses.length === 0 ? (
                  <p className="py-8 text-center text-sm text-slate-400">
                    No businesses found.
                  </p>

                ) : (

                  filteredBusinesses.map((business) => (

                    <div
                      key={business.id}
                      className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 p-4"
                    >

                      <div className="flex min-w-0 items-center gap-3">

                        <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600">
                          <Building2 size={19} />
                        </div>

                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-slate-800">
                            {business.name}
                          </p>

                          <p className="mt-1 truncate text-xs text-slate-400">
                            {business.website_url || "No website added"}
                          </p>

                          <p className="mt-1 text-[10px] text-slate-400">
                            Created: {formatDate(business.created_at)}
                          </p>
                        </div>

                      </div>


                      <span
                        className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${
                          business.is_active
                            ? "bg-emerald-50 text-emerald-700"
                            : "bg-slate-100 text-slate-500"
                        }`}
                      >
                        {business.is_active ? "Active" : "Inactive"}
                      </span>

                    </div>

                  ))
                )}

              </div>

            </section>
          )}


          {/* KNOWLEDGE BASE PAGE */}
{activePage === "Knowledge Base" && (
  <div className="space-y-6">
    <WebsiteIngestion businesses={businesses} />

    <DocumentUpload businesses={businesses} />
  </div>
)}

          {/* CONVERSATIONS PAGE */}
{activePage === "Conversations" && (
  <ChatInterface businesses={businesses} />
)}
          {/* CHATBOT WIDGET PAGE */}
          {activePage === "Chatbot Widget" && (
          <WidgetSettings businesses={businesses} />
)}

          {/* ANALYTICS PAGE */}
{activePage === "Analytics" && (
  <AnalyticsDashboard />
)}

          {/* SETTINGS PAGE */}
          {activePage === "Settings" && (

            <section className="rounded-2xl border border-slate-200 bg-white p-6">

              <h2 className="text-lg font-bold text-slate-900">
                Settings
              </h2>

              <p className="mt-2 text-sm text-slate-500">
                Account and workspace configuration.
              </p>

              <div className="mt-6 rounded-xl border border-slate-100 p-5">

                <div className="flex items-center gap-3">
                  <Bot size={22} className="text-indigo-600" />

                  <div>
                    <p className="text-sm font-semibold">
                      Knowvia AI Engine
                    </p>

                    <p className="mt-1 text-xs text-slate-400">
                      Sentence Transformers · ChromaDB · Groq API
                    </p>
                  </div>

                </div>

              </div>

            </section>
          )}


          {/* FOOTER */}
          <footer className="flex flex-col items-center justify-between gap-2 border-t border-slate-200 py-5 text-xs text-slate-400 sm:flex-row">

            <p>
              © 2026 Knowvia AI. All rights reserved.
            </p>

            <p>
              Knowledge-Driven Virtual Intelligence
            </p>

          </footer>

        </main>

      </div>

    </div>
  );
}
