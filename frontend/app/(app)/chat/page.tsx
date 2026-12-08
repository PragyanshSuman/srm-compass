"use client";
import { useEffect, useRef, useState } from "react";
import { Loader2, MessageCircle, Send } from "lucide-react";
import { Card, PageHeader, WithData } from "@/components/ui";
import { api, ApiError } from "@/lib/api";

type Msg = { role: "user" | "assistant"; content: string };

const SUGGESTIONS = [
  "How many classes can I skip this week?",
  "Which subject needs attention first?",
  "What are my classes tomorrow?",
  "When is the next holiday?",
];

function Chat() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [msgs, busy]);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    const history = msgs;
    setMsgs([...history, { role: "user", content: text }]);
    setInput("");
    setBusy(true);
    try {
      const { reply } = await api<{ reply: string }>("/student/chat", {
        method: "POST",
        body: JSON.stringify({ message: text, history }),
      });
      setMsgs((m) => [...m, { role: "assistant", content: reply }]);
    } catch (e) {
      setMsgs((m) => [...m, { role: "assistant", content: `⚠️ ${(e as ApiError).message}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fade-up max-w-3xl mx-auto">
      <PageHeader icon={MessageCircle} title="Ask AI" sub="Questions about your attendance, marks, timetable and calendar" />
      <Card className="flex flex-col h-[calc(100vh-14rem)]">
        <div className="flex-1 overflow-y-auto space-y-3 pr-1">
          {msgs.length === 0 && (
            <div className="grid sm:grid-cols-2 gap-2">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => send(s)} className="text-left text-sm p-3 rounded-xl border border-token txt-muted hover-surface">
                  {s}
                </button>
              ))}
            </div>
          )}
          {msgs.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : ""}`}>
              <div className={`max-w-[85%] whitespace-pre-wrap text-sm rounded-2xl px-4 py-2.5 ${m.role === "user" ? "brand-soft txt" : "inset txt"}`}>
                {m.content}
              </div>
            </div>
          ))}
          {busy && <Loader2 className="animate-spin txt-muted" size={18} />}
          <div ref={end} />
        </div>
        <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="flex gap-2 mt-3">
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask something…" className="flex-1 inset border border-token rounded-xl px-4 py-2.5 text-sm txt outline-none" />
          <button disabled={busy} aria-label="Send" className="px-4 rounded-xl brand-soft link hover-surface disabled:opacity-50"><Send size={16} /></button>
        </form>
      </Card>
    </div>
  );
}

export default function ChatPage() {
  // WithData makes sure the student's data has loaded before chatting.
  return <WithData>{() => <Chat />}</WithData>;
}
