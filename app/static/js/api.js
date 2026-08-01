// Shared Fetch Utility Wrapper for Smart Cart API

async function requestJSON(url, method = "GET", body = null) {
  const options = {
    method,
    headers: {
      "Accept": "application/json",
    },
    credentials: "include" // crucial for session cookies
  };

  if (body) {
    if (body instanceof FormData) {
      options.body = body;
    } else {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
  }

  const response = await fetch(url, options);

  let data = null;
  const contentType = response.headers.get("content-type");
  if (contentType && contentType.includes("application/json")) {
    data = await response.json();
  } else {
    data = { detail: await response.text() };
  }

  if (!response.ok) {
    const errorMsg = data && data.detail ? data.detail : `HTTP error! status: ${response.status}`;
    const err = new Error(errorMsg);
    err.status = response.status;
    throw err;
  }

  return data;
}

async function getJSON(url) {
  return requestJSON(url, "GET");
}

async function postJSON(url, body) {
  return requestJSON(url, "POST", body);
}

async function patchJSON(url, body) {
  return requestJSON(url, "PATCH", body);
}

async function deleteJSON(url) {
  return requestJSON(url, "DELETE");
}

// Bind to window for easy global access in HTML templates
window.API = {
  getJSON,
  postJSON,
  patchJSON,
  deleteJSON
};
