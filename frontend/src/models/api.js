// src/models/api.js

const API_BASE = "http://127.0.0.1:8000";

export const RagApi = {
    async uploadDocument(file) {
        const formData = new FormData();
        formData.append("file", file);

        const response = await fetch(`${API_BASE}/documents/upload`, {
            method: "POST",
            body: formData,
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(errorText || "Document upload failed");
        }
        return await response.json();
    },

    async queryAssistant(query, sessionId, topK = 3) {
        const response = await fetch(`${API_BASE}/rag/ask`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                query,
                session_id: sessionId || undefined,
                top_k: topK,
            }),
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(errorText || "Assistant query failed");
        }
        return await response.json();
    },

    async getSessionHistory(sessionId) {
        if (!sessionId) return [];
        const response = await fetch(`${API_BASE}/rag/sessions/${sessionId}/history`);
        if (!response.ok) return [];
        const data = await response.json();
        return data.messages || [];
    },
};