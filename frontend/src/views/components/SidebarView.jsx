// src/views/components/SidebarView.jsx
import React from "react";
import { Scale, Clock, UploadCloud, CheckCircle, AlertCircle, Sun, Moon } from "lucide-react";

export function SidebarView({ theme, onToggleTheme, uploadState, onUploadFile, onStartNewSession }) {
    const isDark = theme === "dark";

    return (
        <aside
            className={`w-80 border-r flex flex-col justify-between p-5 transition-colors duration-200 ${isDark ? "border-[#1E293B] bg-[#0F172A]" : "border-[#E2E8F0] bg-[#EEF2F6]"
                }`}
        >
            <div>
                {/* Brand & Theme Toggle */}
                <div className="flex items-center justify-between mb-8">
                    <div className="flex items-center gap-3">
                        <div
                            className={`p-2 rounded-lg border ${isDark ? "bg-[#C5A059]/10 border-[#C5A059]/30" : "bg-[#1E3A8A]/10 border-[#1E3A8A]/20"
                                }`}
                        >
                            <Scale className={`w-6 h-6 ${isDark ? "text-[#C5A059]" : "text-[#1E3A8A]"}`} />
                        </div>
                        <div>
                            <h1
                                className={`text-base font-serif font-bold tracking-wide uppercase ${isDark ? "text-slate-100" : "text-[#0F172A]"
                                    }`}
                            >
                                Juris Assistant
                            </h1>
                            <span
                                className={`text-[10px] tracking-widest font-semibold uppercase ${isDark ? "text-[#C5A059]" : "text-[#B45309]"
                                    }`}
                            >
                                Judicial Intelligence
                            </span>
                        </div>
                    </div>

                    {/* Theme Toggle Button */}
                    <button
                        onClick={onToggleTheme}
                        title={isDark ? "Switch to Federal Parchment" : "Switch to Supreme Bench"}
                        className={`p-2 rounded-lg border transition ${isDark
                                ? "bg-[#131F37] border-[#1E293B] text-[#C5A059] hover:bg-[#1E2E4E]"
                                : "bg-white border-[#E2E8F0] text-[#1E3A8A] hover:bg-slate-100 shadow-sm"
                            }`}
                    >
                        {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
                    </button>
                </div>

                {/* New Session Button */}
                <button
                    onClick={onStartNewSession}
                    className={`w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg font-medium text-xs tracking-wider border transition ${isDark
                            ? "bg-[#131F37] hover:bg-[#1E2E4E] border-[#1E293B] text-slate-200"
                            : "bg-white hover:bg-slate-50 border-[#CBD5E1] text-[#0F172A] shadow-sm"
                        }`}
                >
                    <Clock className={`w-4 h-4 ${isDark ? "text-[#C5A059]" : "text-[#1E3A8A]"}`} />
                    Start New Session
                </button>

                {/* Upload Document Section */}
                <div className="mt-8">
                    <h2
                        className={`text-[11px] uppercase tracking-wider font-semibold mb-2.5 ${isDark ? "text-slate-400" : "text-[#475569]"
                            }`}
                    >
                        Ingest Source Record
                    </h2>
                    <label
                        className={`border border-dashed rounded-xl p-5 flex flex-col items-center justify-center cursor-pointer transition group ${isDark
                                ? "border-[#1E293B] hover:border-[#C5A059]/60 bg-[#131F37]/40"
                                : "border-[#CBD5E1] hover:border-[#1E3A8A]/60 bg-white/80 shadow-sm"
                            }`}
                    >
                        <UploadCloud
                            className={`w-6 h-6 mb-2 transition ${isDark
                                    ? "text-slate-400 group-hover:text-[#C5A059]"
                                    : "text-[#475569] group-hover:text-[#1E3A8A]"
                                }`}
                        />
                        <span
                            className={`text-xs font-medium ${isDark ? "text-slate-300" : "text-[#0F172A]"
                                }`}
                        >
                            Upload Statutory File
                        </span>
                        <span className="text-[10px] text-slate-400 mt-0.5">PDF, DOCX, or Image Document</span>
                        <input
                            type="file"
                            onChange={(e) => onUploadFile(e.target.files[0])}
                            className="hidden"
                            accept=".pdf,.docx,.png,.jpg,.jpeg"
                        />
                    </label>

                    {uploadState && (
                        <div
                            className={`mt-3 p-3 rounded-lg text-xs flex items-start gap-2 border ${uploadState.status === "success"
                                    ? isDark
                                        ? "bg-emerald-950/40 text-emerald-300 border-emerald-800/60"
                                        : "bg-emerald-50 text-emerald-800 border-emerald-300"
                                    : uploadState.status === "error"
                                        ? isDark
                                            ? "bg-rose-950/40 text-rose-300 border-rose-800/60"
                                            : "bg-rose-50 text-rose-800 border-rose-300"
                                        : isDark
                                            ? "bg-[#131F37] text-slate-300 border-[#1E293B]"
                                            : "bg-white text-slate-700 border-[#E2E8F0]"
                                }`}
                        >
                            {uploadState.status === "success" ? (
                                <CheckCircle className="w-4 h-4 shrink-0 mt-0.5 text-emerald-500" />
                            ) : (
                                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-rose-500" />
                            )}
                            <span className="leading-snug">{uploadState.message}</span>
                        </div>
                    )}
                </div>
            </div>

            {/* Engine Status */}
            <div
                className={`text-[11px] flex items-center justify-between border-t pt-4 ${isDark ? "text-slate-500 border-[#1E293B]" : "text-slate-400 border-[#E2E8F0]"
                    }`}
            >
                <span>Qwen2.5-1.5B Local Engine</span>
                <div className="flex items-center gap-1.5">
                    <span className="inline-block w-2 h-2 rounded-full bg-emerald-500"></span>
                    <span className={`text-[10px] ${isDark ? "text-slate-400" : "text-slate-500"}`}>
                        Ready
                    </span>
                </div>
            </div>
        </aside>
    );
}