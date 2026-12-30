// api.js - every call to the Python server lives here
async function call(path, options) {
  const response = await fetch(`/api${path}`, options);
  if (response.ok) return response.json();

  // Our own error messages arrive as { detail: "..." }
  const problem = await response.json().catch(() => ({}));
  throw new Error(
    typeof problem.detail === "string"
      ? problem.detail
      : "Can't reach the Python server. Is it running in the other terminal?",
  );
}

function sendJson(body) {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

export const sendMessage = (chatId, text, style) =>
  call("/chat", sendJson({ chat_id: chatId, text, style }));

export const searchClothes = (query, country) =>
  call(`/search?${new URLSearchParams({ q: query, country })}`);

export const listCloset = () => call("/closet");
export const addToCloset = (product) => call("/closet", sendJson(product));
export const removeFromCloset = (id) => call(`/closet/${id}`, { method: "DELETE" });
