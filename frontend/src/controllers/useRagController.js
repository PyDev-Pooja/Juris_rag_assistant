// src/controllers/useRagController.js

import { useState, useEffect, useCallback } from "react";
import { RagApi } from "../models/api";
import { SessionModel } from "../models/sessionModel";

export function useRagController() {
    const [sessionId, setSessionId] = useState(SessionModel.getSavedSessionId);
    const [theme, setTheme] = useState(SessionModel.getSavedTheme); // "dark" | "light"
    const [messages, setMessages] = useState([]);
    const [isLoading, setIsLoading] = useState(false);
    const [uploadState, setUploadState] = useState(null);
    const [activeCitation, setActiveCitation] = useState(null);

    useEffect(() => {
        if (sessionId) {
            RagApi.getSessionHistory(sessionId).then((history) => {
                setMessages(history);
            });
        }
    }, [sessionId]);

    const toggleTheme = useCallback(() => {
        setTheme((prev) => {
            const nextTheme = prev === "dark" ? "light" : "dark";
            SessionModel.saveTheme(nextTheme);
            return nextTheme;
        });
    }, []);

    const handleUploadFile = useCallback(async (file) => {
        if (!file) return;

        setUploadState({ status: "loading", message: `Indexing ${file.name}...` });
        try {
            const data = await RagApi.uploadDocument(file);
            setUploadState({
                status: "success",
                message: `Indexed ${data.file_name} (${data.total_chunks} chunks, ${data.total_pages} pages).`,
            });
        } catch (err) {
            setUploadState({ status: "error", message: `Failed: ${err.message}` });
        }
    }, []);

    const handleSendMessage = useCallback(
        async (queryText) => {
            if (!queryText.trim() || isLoading) return;

            setMessages((prev) => [...prev, { role: "user", content: queryText }]);
            setIsLoading(true);

            try {
                const response = await RagApi.queryAssistant(queryText, sessionId);

                if (!sessionId && response.session_id) {
                    setSessionId(response.session_id);
                    SessionModel.saveSessionId(response.session_id);
                }

                setMessages((prev) => [
                    ...prev,
                    {
                        role: "assistant",
                        content: response.answer,
                        is_grounded: response.is_grounded,
                        citations: response.citations || [],
                        refusal_reason: response.refusal_reason,
                    },
                ]);
            } catch (err) {
                setMessages((prev) => [
                    ...prev,
                    {
                        role: "assistant",
                        content: "An error occurred while generating the legal response.",
                        is_grounded: false,
                        citations: [],
                    },
                ]);
            } finally {
                setIsLoading(false);
            }
        },
        [sessionId, isLoading]
    );

    const handleStartNewSession = useCallback(() => {
        SessionModel.clearSession();
        setSessionId("");
        setMessages([]);
        setActiveCitation(null);
        setUploadState(null);
    }, []);

    const handleSelectCitation = useCallback((citation) => {
        setActiveCitation(citation);
    }, []);

    const handleCloseCitation = useCallback(() => {
        setActiveCitation(null);
    }, []);

    return {
        state: {
            sessionId,
            theme,
            messages,
            isLoading,
            uploadState,
            activeCitation,
        },
        actions: {
            onToggleTheme: toggleTheme,
            onUploadFile: handleUploadFile,
            onSendMessage: handleSendMessage,
            onStartNewSession: handleStartNewSession,
            onSelectCitation: handleSelectCitation,
            onCloseCitation: handleCloseCitation,
        },
    };
}