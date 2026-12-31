// src/views/components/CitationDrawerView.jsx
import React from "react";
import { FileText, X } from "lucide-react";

export function CitationDrawerView({ theme, citation, onClose }) {
    if (!citation) return null;
    const isDark = theme === "dark";

    return (
        <aside
            className={`w-96 border-l p-6 flex flex-col justify-between transition-colors duration-200 ${isDark ? "border-[#1E293B] bg-[#0F172A]" : "border-[#E2E8F0] bg-white shadow-xl"
                }`}
        >
            <div>
                <div
                    className={`flex items-center justify-between pb-4 border-b ${isDark ? "border-[#1E293B]" : "border-[#E2E8F0]"
                        }`}
                >
                    <div className="flex items-center gap-2">
                        <FileText
                            className={`w-4 h-4 ${isDark ? "text-[#C5A059]" : "text-[#1E3A8A]"}`}
                        />
                        <h3
                            className={`text-sm font-semibold truncate ${isDark ? "text-slate-200" : "text-[#0F172A]"
                                }`}
                        >
                            {citation.file_name}
                        </h3>
                    </div>
                    <button
                        onClick={onClose}
                        className={`transition ${isDark ? "text-slate-400 hover:text-white" : "text-slate-400 hover:text-[#0F172A]"
                            }`}
                    >
                        <X className="w-4 h-4" />
                    </button>
                </div>

                <div className="mt-5 space-y-4">
                    <div
                        className={`flex justify-between items-center px-3 py-2 rounded-lg border text-xs ${isDark ? "bg-[#131F37] border-[#1E293B]" : "bg-[#F8F9FA] border-[#E2E8F0]"
                            }`}
                    >
                        <span className={isDark ? "text-slate-400 font-medium" : "text-[#475569] font-medium"}>
                            Page Index:
                        </span>
                        <span
                            className={`font-mono font-semibold ${isDark ? "text-[#C5A059]" : "text-[#B45309]"
                                }`}
                        >
                            {citation.page_number}
                        </span>
                    </div>

                    <div className="text-xs">
                        <span className={isDark ? "text-slate-400 font-medium" : "text-[#475569] font-medium"}>
                            Verified Statutory Extract:
                        </span>
                        <div
                            className={`mt-2 p-3.5 rounded-xl text-xs leading-relaxed border max-h-96 overflow-y-auto font-mono ${isDark
                                    ? "bg-[#0B1325] text-slate-300 border-[#1E293B]"
                                    : "bg-[#F8F9FA] text-[#0F172A] border-[#E2E8F0]"
                                }`}
                        >
                            {citation.content}
                        </div>
                    </div>
                </div>
            </div>
        </aside>
    );
}