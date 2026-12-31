// src/views/AssistantView.jsx
import React from "react";
import { SidebarView } from "./components/SidebarView";
import { ChatView } from "./components/ChatView";
import { CitationDrawerView } from "./components/CitationDrawerView";

export function AssistantView({ state, actions }) {
    return (
        <div className={`flex h-screen font-sans ${state.theme === "dark" ? "dark" : ""}`}>
            <SidebarView
                theme={state.theme}
                onToggleTheme={actions.onToggleTheme}
                uploadState={state.uploadState}
                onUploadFile={actions.onUploadFile}
                onStartNewSession={actions.onStartNewSession}
            />
            <ChatView
                theme={state.theme}
                messages={state.messages}
                isLoading={state.isLoading}
                onSendMessage={actions.onSendMessage}
                onSelectCitation={actions.onSelectCitation}
            />
            <CitationDrawerView
                theme={state.theme}
                citation={state.activeCitation}
                onClose={actions.onCloseCitation}
            />
        </div>
    );
}