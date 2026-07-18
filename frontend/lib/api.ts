const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api";

export async function fetchChat(query: string, sessionId: string) {
  const response = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message: query }),
  });

  if (!response.ok) throw new Error("Failed to fetch chat response");
  return response.body?.getReader();
}

export async function fetchChatHistory(chatId: string) {
  const response = await fetch(`${API_BASE}/chat/${chatId}`);
  return response.json();
}

export async function deleteChat(chatId: string) {
  await fetch(`${API_BASE}/chat/${chatId}`, { method: "DELETE" });
}

export async function uploadFile(
  file: File,
  sessionId: string,
  onProgress?: (pct: number) => void
) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/upload`, {
    method: "POST",
    headers: { "session-id": sessionId },
    body: formData,
  });

  return response.json();
}

export async function transcribeAudio(audioBlob: Blob) {
  const formData = new FormData();
  formData.append("file", audioBlob, "recording.webm");

  const response = await fetch(`${API_BASE}/voice/transcribe`, {
    method: "POST",
    body: formData,
  });

  const data = await response.json();
  return data.text as string;
}
