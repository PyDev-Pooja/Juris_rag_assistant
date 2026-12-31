// src/models/sessionModel.js

const SESSION_STORAGE_KEY = "juris_rag_session_id";
const THEME_STORAGE_KEY = "juris_rag_theme";

export const SessionModel = {
    getSavedSessionId() {
        return localStorage.getItem(SESSION_STORAGE_KEY) || "";
    },

    saveSessionId(id) {
        if (id) {
            localStorage.setItem(SESSION_STORAGE_KEY, id);
        } else {
            localStorage.removeItem(SESSION_STORAGE_KEY);
        }
    },

    clearSession() {
        localStorage.removeItem(SESSION_STORAGE_KEY);
    },

    getSavedTheme() {
        return localStorage.getItem(THEME_STORAGE_KEY) || "dark"; // "dark" = Supreme Bench, "light" = Federal Parchment
    },

    saveTheme(theme) {
        localStorage.setItem(THEME_STORAGE_KEY, theme);
    },
};