// src/views/components/ChatView.jsx
import React, { useState, useRef, useEffect } from "react";
import { Send, FileText, Scale } from "lucide-react";

export function ChatView({ theme, messages, isLoading, onSendMessage, onSelectCitation }) {
    const [inputText, setInputText] = useState("");
    const chatBottomRef = useRef(null);
    const isDark = theme === "dark";

    useEffect(() => {
        chatBottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, isLoading]);

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!inputText.trim()) return;
        onSendMessage(inputText);
        setInputText("");
    };

    return (
        <main
            className={`flex-1 flex flex-col transition-colors duration-200 ${isDark ? "bg-[#0B1325]" : "bg-[#F8F9FA]"
                }`}
        >
            {/* Messages Feed */}
            <div className="flex-1 overflow-y-auto p-8 space-y-5">
                {messages.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto">
                        <div
                            className={`p-4 rounded-2xl border mb-4 shadow-sm ${isDark ? "bg-[#131F37] border-[#1E293B]" : "bg-white border-[#E2E8F0]"
                                }`}
                        >
                            <Scale className={`w-10 h-10 ${isDark ? "text-[#C5A059]" : "text-[#1E3A8A]"}`} />
                        </div>
                        <h3
                            className={`text-base font-serif font-bold ${isDark ? "text-slate-200" : "text-[#0F172A]"
                                }`}
                        >
                            Judicial Record Assistant
                        </h3>
                        <p
                            className={`text-xs mt-1 leading-relaxed ${isDark ? "text-slate-400" : "text-[#475569]"
                                }`}
                        >
                            Inquire regarding statutory penalties, sections, or procedural codes from your ingested records.
                        </p>
                    </div>
                ) : (
                    messages.map((m, idx) => (
                        <div
                            key={idx}
                            className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
                        >
                            <div
                                className={`max-w-2xl px-5 py-4 rounded-2xl text-sm leading-relaxed border ${m.role === "user"
                                        ? isDark
                                            ? "bg-[#1E2E4E] text-slate-100 rounded-br-none border-[#2B3E68]"
                                            : "bg-[#1E3A8A] text-white rounded-br-none border-[#1E3A8A] shadow-sm"
                                        : isDark
                                            ? "bg-[#131F37] text-slate-200 rounded-bl-none border-[#1E293B]"
                                            : "bg-white text-[#0F172A] rounded-bl-none border-[#E2E8F0] shadow-sm"
                                    }`}
                            >
                                <p className="whitespace-pre-wrap">{m.content}</p>

                                {/* Citations Tag Strip */}
                                {m.citations && m.citations.length > 0 && (
                                    <div
                                        className={`mt-3 pt-3 border-t flex flex-wrap gap-2 ${isDark ? "border-[#1E293B]" : "border-[#E2E8F0]"
                                            }`}
                                    >
                                        {m.citations.map((c, cIdx) => (
                                            <button
                                                key={cIdx}
                                                onClick={() => onSelectCitation(c)}
                                                className={`inline-flex items-center gap-1.5 text-[11px] px-2.5 py-1 rounded-md border transition ${isDark
                                                        ? "bg-[#0B1325] hover:bg-[#1E293B] text-[#C5A059] border-[#1E293B] hover:border-[#C5A059]/40"
                                                        : "bg-[#F8F9FA] hover:bg-slate-100 text-[#B45309] border-[#CBD5E1] hover:border-[#B45309]/50"
                                                    }`}
                                            >
                                                <FileText
                                                    className={`w-3 h-3 ${isDark ? "text-[#C5A059]" : "text-[#B45309]"}`}
                                                />
                                                <span>
                                                    {c.file_name} (p. {c.page_number})
                                                </span>
                                            </button>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>
                    ))
                )}

                {isLoading && (
                    <div
                        className={`flex items-center gap-2 text-xs italic ${isDark ? "text-slate-400" : "text-[#475569]"
                            }`}
                    >
                        <div
                            className={`animate-spin rounded-full h-3 w-3 border-b-2 ${isDark ? "border-[#C5A059]" : "border-[#1E3A8A]"
                                }`}
                        ></div>
                        Evaluating legal context & drafting grounded response...
                    </div>
                )}
                <div ref={chatBottomRef} />
            </div>

            {/* Input Box */}
            <form
                onSubmit={handleSubmit}
                className={`p-4 border-t backdrop-blur-md transition-colors ${isDark
                        ? "border-[#1E293B] bg-[#0F172A]/70"
                        : "border-[#E2E8F0] bg-white/80"
                    }`}
            >
                <div className="flex gap-2 max-w-4xl mx-auto">
                    <input
                        type="text"
                        value={inputText}
                        onChange={(e) => setInputText(e.target.value)}
                        placeholder="Type statutory or procedure question (e.g. 'What is the punishment under Section 302 IPC?')..."
                        className={`flex-1 border rounded-xl px-4 py-3 text-sm transition focus:outline-none ${isDark
                                ? "bg-[#131F37] border-[#1E293B] text-slate-100 placeholder-slate-500 focus:border-[#C5A059]"
                                : "bg-white border-[#CBD5E1] text-[#0F172A] placeholder-slate-400 focus:border-[#1E3A8A] shadow-sm"
                            }`}
                    />
                    <button
                        type="submit"
                        disabled={isLoading || !inputText.trim()}
                        className={`disabled:opacity-40 px-5 py-3 rounded-xl transition flex items-center justify-center font-semibold text-sm shadow-md ${isDark
                                ? "bg-[#C5A059] hover:bg-[#DFB76C] text-[#0B1325]"
                                : "bg-[#1E3A8A] hover:bg-[#1E2E4E] text-white"
                            }`}
                    >
                        <Send className="w-4 h-4" />
                    </button>
                </div>
            </form>
        </main>
    );
}