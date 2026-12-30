
import { useEffect, useState } from "react";

import {
  Building2,
  Database,
  MessageSquare,
  Users,
  CheckCircle2,
  AlertCircle,
  Clock3,
  Globe,
  FileText,
  RefreshCw,
  LoaderCircle,
  TrendingUp,
  Bot
} from "lucide-react";

import { api } from "../services/api";


function StatCard({ title, value, description, icon: Icon }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-slate-500">
          {title}
        </p>

        <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
          <Icon size={20} />
        </div>
      </div>

      <p className="mt-5 text-3xl font-bold text-slate-900">
        {Number(value || 0).toLocaleString()}
      </p>

      <p className="mt-2 text-xs text-slate-400">
        {description}
      </p>
    </div>
  );
}


function formatDate(value) {
  return new Date(`${value}T00:00:00`).toLocaleDateString(
    "en-IN",
    {
      day: "numeric",
      month: "short"
    }
  );
}


export default function AnalyticsDashboard() {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState(null);


  async function loadAnalytics(isRefresh = false) {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const result = await api.get("/analytics/overview");

      setAnalytics(result);
      setLastUpdated(new Date());
    } catch (err) {
      setError(
        err.message || "Unable to load analytics data."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }


  useEffect(() => {
    loadAnalytics();
  }, []);


  if (loading) {
    return (
      <div className="flex items-center justify-center gap-3 py-20 text-sm text-slate-500">
        <LoaderCircle className="animate-spin" size={22} />
        Loading analytics...
      </div>
    );
  }


  if (error && !analytics) {
    return (
      <div className="rounded-2xl border border-red-200 bg-red-50 p-6">
        <div className="flex items-center gap-2 text-sm text-red-700">
          <AlertCircle size={19} />
          {error}
        </div>

        <button
          onClick={() => loadAnalytics()}
          className="mt-4 rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white"
        >
          Try again
        </button>
      </div>
    );
  }


  if (!analytics) return null;


  const businesses = analytics.businesses;
  const knowledge = analytics.knowledge;
  const conversations = analytics.conversations;
  const messages = analytics.messages;

  const dailyActivity = analytics.daily_activity || [];
  const popularQuestions = analytics.popular_questions || [];

  const maxActivity = Math.max(
    1,
    ...dailyActivity.flatMap((day) => [
      day.conversations,
      day.messages
    ])
  );


  const summaryCards = [
    {
      title: "Total Businesses",
      value: businesses.total,
      description: `${businesses.active} active businesses`,
      icon: Building2
    },
    {
      title: "Knowledge Sources",
      value: knowledge.total,
      description: `${knowledge.websites} websites · ${knowledge.documents} documents`,
      icon: Database
    },
    {
      title: "Conversations",
      value: conversations.total,
      description: `${conversations.visitor} website visitor conversations`,
      icon: MessageSquare
    },
    {
      title: "Total Messages",
      value: messages.total,
      description: `${messages.user} user · ${messages.assistant} AI messages`,
      icon: TrendingUp
    }
  ];


  return (
    <div className="space-y-7">

      {/* PAGE HEADER */}
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">

        <div>
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-indigo-600">
            <TrendingUp size={15} />
            WORKSPACE PERFORMANCE
          </div>

          <h2 className="text-2xl font-bold text-slate-900">
            Analytics Overview
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            Monitor your businesses, knowledge sources and AI activity.
          </p>

          {lastUpdated && (
            <p className="mt-1 text-xs text-slate-400">
              Last updated: {lastUpdated.toLocaleTimeString()}
            </p>
          )}
        </div>


        <button
          onClick={() => loadAnalytics(true)}
          disabled={refreshing}
          className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw
            size={17}
            className={refreshing ? "animate-spin" : ""}
          />
          Refresh analytics
        </button>

      </section>


      {error && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-700">
          Refresh failed: {error}. Showing the last successfully loaded data.
        </div>
      )}


      {/* SUMMARY CARDS */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {summaryCards.map((card) => (
          <StatCard
            key={card.title}
            {...card}
          />
        ))}

      </section>


      {/* BUSINESS AND KNOWLEDGE DETAILS */}
      <section className="grid grid-cols-1 gap-5 lg:grid-cols-2">

        <div className="rounded-2xl border border-slate-200 bg-white p-5">

          <div className="mb-5 flex items-center gap-3">
            <Building2 className="text-indigo-600" size={21} />

            <h3 className="font-bold text-slate-900">
              Business Statistics
            </h3>
          </div>


          <div className="grid grid-cols-2 gap-4">

            <div className="rounded-xl bg-slate-50 p-4">
              <p className="text-xs text-slate-500">
                Active
              </p>

              <p className="mt-2 text-2xl font-bold text-emerald-600">
                {businesses.active}
              </p>
            </div>


            <div className="rounded-xl bg-slate-50 p-4">
              <p className="text-xs text-slate-500">
                Inactive
              </p>

              <p className="mt-2 text-2xl font-bold text-slate-600">
                {businesses.inactive}
              </p>
            </div>

          </div>

          <p className="mt-4 text-xs text-slate-400">
            Total registered businesses: {businesses.total}
          </p>

        </div>


        <div className="rounded-2xl border border-slate-200 bg-white p-5">

          <div className="mb-5 flex items-center gap-3">
            <Database className="text-indigo-600" size={21} />

            <h3 className="font-bold text-slate-900">
              Knowledge Base Statistics
            </h3>
          </div>


          <div className="grid grid-cols-2 gap-4">

            <div className="flex items-center gap-3 rounded-xl bg-slate-50 p-3">
              <Globe size={20} className="text-indigo-600" />

              <div>
                <p className="text-xl font-bold">
                  {knowledge.websites}
                </p>
                <p className="text-xs text-slate-500">
                  Websites
                </p>
              </div>
            </div>


            <div className="flex items-center gap-3 rounded-xl bg-slate-50 p-3">
              <FileText size={20} className="text-indigo-600" />

              <div>
                <p className="text-xl font-bold">
                  {knowledge.documents}
                </p>
                <p className="text-xs text-slate-500">
                  Documents
                </p>
              </div>
            </div>

          </div>


          <div className="mt-5 space-y-3">

            {[
              {
                label: "Completed",
                value: knowledge.completed,
                color: "bg-emerald-500",
                icon: CheckCircle2
              },
              {
                label: "Failed",
                value: knowledge.failed,
                color: "bg-red-500",
                icon: AlertCircle
              },
              {
                label: "Pending",
                value: knowledge.pending,
                color: "bg-amber-500",
                icon: Clock3
              },
              {
                label: "Processing",
                value: knowledge.processing,
                color: "bg-blue-500",
                icon: LoaderCircle
              }
            ].map((item) => {
              const percentage = knowledge.total
                ? (item.value / knowledge.total) * 100
                : 0;

              const Icon = item.icon;

              return (
                <div key={item.label}>

                  <div className="mb-1 flex justify-between text-xs">
                    <span className="flex items-center gap-2 text-slate-600">
                      <Icon size={14} />
                      {item.label}
                    </span>

                    <strong>{item.value}</strong>
                  </div>

                  <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full ${item.color}`}
                      style={{ width: `${percentage}%` }}
                    />
                  </div>

                </div>
              );
            })}

          </div>

        </div>

      </section>


      {/* CONVERSATION DETAILS */}
      <section className="grid grid-cols-1 gap-5 lg:grid-cols-2">

        <div className="rounded-2xl border border-slate-200 bg-white p-5">

          <div className="mb-5 flex items-center gap-3">
            <MessageSquare className="text-indigo-600" size={21} />

            <h3 className="font-bold text-slate-900">
              Conversation Statistics
            </h3>
          </div>


          <div className="space-y-4">

            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="text-sm text-slate-600">
                Website visitor conversations
              </span>

              <strong>{conversations.visitor}</strong>
            </div>


            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="text-sm text-slate-600">
                Dashboard conversations
              </span>

              <strong>{conversations.dashboard}</strong>
            </div>


            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="flex items-center gap-2 text-sm text-slate-600">
                <Users size={16} />
                Unique website visitors
              </span>

              <strong>{conversations.unique_visitors}</strong>
            </div>

          </div>

        </div>


        <div className="rounded-2xl border border-slate-200 bg-white p-5">

          <div className="mb-5 flex items-center gap-3">
            <Bot className="text-indigo-600" size={21} />

            <h3 className="font-bold text-slate-900">
              Message Statistics
            </h3>
          </div>


          <div className="grid grid-cols-2 gap-4">

            <div className="rounded-xl bg-indigo-50 p-4">
              <p className="text-xs text-indigo-600">
                User Messages
              </p>

              <p className="mt-2 text-3xl font-bold text-slate-900">
                {messages.user}
              </p>
            </div>


            <div className="rounded-xl bg-emerald-50 p-4">
              <p className="text-xs text-emerald-700">
                AI Responses
              </p>

              <p className="mt-2 text-3xl font-bold text-slate-900">
                {messages.assistant}
              </p>
            </div>

          </div>

          <p className="mt-4 text-xs text-slate-400">
            Total messages exchanged: {messages.total}
          </p>

        </div>

      </section>


      {/* DAILY ACTIVITY CHART */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5">

        <div className="mb-5">
          <h3 className="font-bold text-slate-900">
            Daily Activity
          </h3>

          <p className="mt-1 text-xs text-slate-500">
            Conversation and message activity over the last seven days.
          </p>
        </div>


        <div className="mb-5 flex flex-wrap gap-5 text-xs text-slate-500">

          <span className="flex items-center gap-2">
            <span className="h-3 w-3 rounded-sm bg-indigo-500" />
            Conversations
          </span>

          <span className="flex items-center gap-2">
            <span className="h-3 w-3 rounded-sm bg-emerald-500" />
            Messages
          </span>

        </div>


        <div className="grid grid-cols-7 gap-2">

          {dailyActivity.map((day) => {

            const conversationHeight =
              (day.conversations / maxActivity) * 100;

            const messageHeight =
              (day.messages / maxActivity) * 100;

            return (
              <div
                key={day.date}
                className="min-w-0 text-center"
              >

                <div className="flex h-44 items-end justify-center gap-1 border-b border-slate-200 pb-2">

                  <div
                    title={`${day.conversations} conversations`}
                    className="w-3 rounded-t bg-indigo-500"
                    style={{
                      height: `${Math.max(conversationHeight, day.conversations ? 3 : 0)}%`
                    }}
                  />


                  <div
                    title={`${day.messages} messages`}
                    className="w-3 rounded-t bg-emerald-500"
                    style={{
                      height: `${Math.max(messageHeight, day.messages ? 3 : 0)}%`
                    }}
                  />

                </div>

                <p className="mt-2 truncate text-[10px] text-slate-500">
                  {formatDate(day.date)}
                </p>

              </div>
            );
          })}

        </div>

      </section>


      {/* POPULAR OPENING QUESTIONS */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5">

        <div className="mb-5">
          <h3 className="font-bold text-slate-900">
            Popular Conversation Starters
          </h3>

          <p className="mt-1 text-xs text-slate-500">
            Most frequently repeated initial conversation questions, grouped by conversation title.
          </p>
        </div>


        {popularQuestions.length === 0 ? (

          <p className="py-6 text-center text-sm text-slate-400">
            No conversation starters available yet.
          </p>

        ) : (

          <div className="space-y-3">

            {popularQuestions.map((item, index) => (
              <div
                key={`${item.question}-${index}`}
                className="flex items-start justify-between gap-4 rounded-xl border border-slate-100 p-4"
              >

                <div className="flex min-w-0 items-start gap-3">

                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-xs font-bold text-indigo-600">
                    {index + 1}
                  </span>

                  <p className="text-sm leading-6 text-slate-700">
                    {item.question}
                  </p>

                </div>


                <span className="shrink-0 rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-600">
                  {item.count} {item.count === 1 ? "time" : "times"}
                </span>

              </div>
            ))}

          </div>

        )}

      </section>


      <footer className="flex items-center gap-2 border-t border-slate-200 py-4 text-xs text-slate-400">
        <CheckCircle2 size={14} className="text-emerald-500" />
        Analytics retrieved from your Knowvia AI database.
      </footer>

    </div>
  );
}
