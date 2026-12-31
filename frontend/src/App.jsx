// src/App.jsx

import React from "react";
import { useRagController } from "./controllers/useRagController";
import { AssistantView } from "./views/AssistantView";

export default function App() {
    const { state, actions } = useRagController();

    return <AssistantView state={state} actions={actions} />;
}