
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";


async function request(endpoint, options = {}) {
  const token = sessionStorage.getItem("knowvia_access_token");

  const headers = {
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const error = new Error(
      data?.detail || `API request failed: ${response.status}`
    );
    error.status = response.status;
    throw error;
  }

  return data;
}


export const api = {
  get: (endpoint) => request(endpoint),

  post: (endpoint, body) =>
    request(endpoint, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  patch: (endpoint, body) =>
    request(endpoint, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  delete: (endpoint) =>
    request(endpoint, {
      method: "DELETE",
    }),
};


// Authentication APIs
export const authAPI = {
  login: (credentials) =>
    api.post("/auth/login", credentials),

  register: (userData) =>
    api.post("/auth/register", userData),

  getProfile: () =>
    api.get("/auth/me"),

  logout: () => {
    sessionStorage.removeItem("knowvia_access_token");
  },
};


// Business APIs
export const businessAPI = {
  getAll: () => api.get("/businesses/"),

  create: (businessData) =>
    api.post("/businesses/", businessData),
};


// Knowledge source APIs
export const knowledgeAPI = {
  addWebsite: (businessId, sourceUrl) =>
    api.post(
      `/businesses/${businessId}/knowledge-sources/`,
      {
        source_url: sourceUrl,
      }
    ),

  getSources: (businessId) =>
    api.get(
      `/businesses/${businessId}/knowledge-sources/`
    ),

  processSource: (businessId, sourceId) =>
    api.post(
      `/businesses/${businessId}/knowledge-sources/${sourceId}/process`,
      {}
    ),
};


// Conversation management APIs
export const conversationAPI = {
  create: (businessId, title) =>
    api.post(
      `/businesses/${businessId}/conversations/`,
      { title }
    ),

  getAll: (businessId) =>
    api.get(
      `/businesses/${businessId}/conversations/`
    ),

  getById: (businessId, conversationId) =>
    api.get(
      `/businesses/${businessId}/conversations/${conversationId}`
    ),

  sendMessage: (businessId, conversationId, question) =>
    api.post(
      `/businesses/${businessId}/conversations/${conversationId}/messages`,
      { question }
    )
};


// Embeddable chatbot widget APIs
export const widgetAPI = {
  get: (businessId) =>
    api.get(`/businesses/${businessId}/widget/`),

  create: (businessId, allowedDomains = []) =>
    api.post(
      `/businesses/${businessId}/widget/`,
      {
        allowed_domains: allowedDomains
      }
    ),

  update: (businessId, widgetData) =>
    api.patch(
      `/businesses/${businessId}/widget/`,
      widgetData
    )
};

// Document ingestion API
export const documentAPI = {
  upload: async (businessId, file) => {
    const token = sessionStorage.getItem("knowvia_access_token");

    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(
      `${API_BASE_URL}/businesses/${businessId}/documents/upload`,
      {
        method: "POST",
        headers: token
          ? { Authorization: `Bearer ${token}` }
          : {},
        body: formData
      }
    );

    const data = await response.json().catch(() => null);

    if (!response.ok) {
      throw new Error(
        data?.detail || `Upload failed: ${response.status}`
      );
    }

    return data;
  }
};
