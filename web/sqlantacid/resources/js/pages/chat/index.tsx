import { Head, router } from '@inertiajs/react';
import { Send, Database, Lightbulb } from 'lucide-react';
import { useState } from 'react';
import { toast } from 'sonner';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';

type ActiveChat = {
    id: number;
    question: string;
    evidence: string | null;
    db_schema: string;
    final_sql: string;
};

type PageProps = {
    active: ActiveChat | null;
};

type GenerateResponse = {
    id: number | null;
    sql?: string;
    message?: string;
    errors?: Record<string, string[]>;
};

/** Laravel sets a CSRF token in the XSRF-TOKEN cookie; fetch must echo it back in a header. */
function xsrfToken(): string {
    const match = document.cookie.match(/(?:^|;\s*)XSRF-TOKEN=([^;]+)/);

    return match ? decodeURIComponent(match[1]) : '';
}

export default function ChatPage({ active }: PageProps) {
    // Re-mount the form when switching between saved chats.
    return <Chat key={active?.id ?? 'new'} active={active} />;
}

function Chat({ active }: PageProps) {
    const [message, setMessage] = useState(active?.question ?? '');
    const [schema, setSchema] = useState(active?.db_schema ?? '');
    const [evidence, setEvidence] = useState(active?.evidence ?? '');
    const [sqlOutput, setSqlOutput] = useState(active?.final_sql ?? '');
    const [isGenerating, setIsGenerating] = useState(false);

    const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
        event.preventDefault();

        if (!message.trim() || !schema.trim()) {
            toast.error('Please fill in the question and the database schema.');

            return;
        }

        setSqlOutput('');
        setIsGenerating(true);

        try {
            const response = await fetch('/chat/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Accept: 'application/json',
                    'X-XSRF-TOKEN': xsrfToken(),
                },
                body: JSON.stringify({ question: message, evidence, schema }),
            });
            const data: GenerateResponse = await response
                .json()
                .catch(() => ({ id: null }));

            if (!response.ok) {
                const firstError = data.errors
                    ? Object.values(data.errors)[0]?.[0]
                    : undefined;
                toast.error(
                    firstError ?? data.message ?? 'Failed to generate SQL.',
                );

                return;
            }

            setSqlOutput(data.sql ?? '');

            if (data.id) {
                router.reload({ only: ['history'] });
            }
        } catch {
            toast.error('Could not reach the server.');
        } finally {
            setIsGenerating(false);
        }
    };

    const cleanSQL = sqlOutput.trim();

    return (
        <>
            <Head title="ChatSQL" />
            <div className="relative flex flex-1 items-center justify-center overflow-hidden px-4 py-10">
                {/* Background grid */}
                <div
                    className="pointer-events-none absolute inset-0"
                    style={{
                        backgroundImage: `
                            linear-gradient(var(--grid-line) 1px, transparent 1px),
                            linear-gradient(90deg, var(--grid-line) 1px, transparent 1px)
                        `,
                        backgroundSize: '48px 48px',
                    }}
                />

                {/* Glow orbs */}
                <div className="pointer-events-none absolute top-0 left-1/2 h-64 w-[420px] -translate-x-1/2 rounded-full bg-blue-400/10 blur-[80px]" />
                <div className="pointer-events-none absolute right-[10%] bottom-10 h-48 w-48 rounded-full bg-violet-400/10 blur-[80px]" />

                <div className="relative z-10 flex w-full max-w-2xl flex-col items-center gap-8">
                    {/* Heading */}
                    <div className="flex flex-col items-center gap-3 text-center">
                        <div className="inline-flex items-center gap-1.5 rounded-full border border-blue-500/30 bg-blue-500/10 px-3 py-1 font-mono text-[10px] tracking-widest text-blue-600 uppercase dark:text-blue-400">
                            <span className="size-1.5 animate-pulse rounded-full bg-blue-500 dark:bg-blue-400" />
                            SQL Assistant
                        </div>

                        <h1 className="text-3xl font-semibold tracking-tight text-gray-900 sm:text-[32px] dark:text-white/95">
                            What&apos;s on the{' '}
                            <span className="bg-gradient-to-r from-blue-500 to-violet-500 bg-clip-text text-transparent">
                                agenda
                            </span>{' '}
                            today?
                        </h1>

                        <p className="max-w-md text-[13px] leading-relaxed text-gray-500 dark:text-white/30">
                            Paste your CREATE TABLE statements, ask a question
                            in plain language, and get a repaired SQL query
                            back.
                        </p>
                    </div>

                    {/* Chat box */}
                    <form
                        onSubmit={handleSubmit}
                        className="w-full overflow-hidden rounded-[20px] border border-gray-200 bg-white shadow-sm dark:border-white/10 dark:bg-white/[0.03] dark:shadow-none"
                    >
                        {/* Question input */}
                        <div className="flex items-center gap-3 px-4 py-3.5">
                            <Input
                                autoFocus
                                placeholder="Ask anything ..."
                                value={message}
                                onChange={(e) => setMessage(e.target.value)}
                                disabled={isGenerating}
                                className="h-auto flex-1 border-0 bg-transparent px-0 text-[13.5px] text-gray-800 shadow-none ring-0 placeholder:text-gray-400 focus-visible:ring-0 disabled:opacity-50 dark:text-white/80 dark:placeholder:text-white/20"
                            />
                            <button
                                type="submit"
                                aria-label="Send message"
                                disabled={isGenerating}
                                className="inline-flex h-[38px] w-[38px] shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-violet-500 shadow-[0_4px_16px_rgba(79,120,240,0.25)] transition hover:opacity-90 disabled:opacity-50"
                            >
                                <Send className="size-4 text-white" />
                            </button>
                        </div>

                        {/* Divider */}
                        <div className="h-px bg-gray-100 dark:bg-white/[0.06]" />

                        {/* Panels */}
                        <div className="grid md:grid-cols-2">
                            <div className="space-y-2.5 border-b border-gray-100 p-4 md:border-r md:border-b-0 dark:border-white/[0.06]">
                                <label className="flex items-center gap-1.5 font-mono text-[10px] tracking-widest text-gray-400 uppercase dark:text-white/25">
                                    <Database className="size-3 text-blue-500/70 dark:text-blue-400/70" />
                                    Database Schema (CREATE TABLE)
                                </label>
                                <Textarea
                                    required
                                    placeholder={`CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\nCREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, total_amount REAL);`}
                                    value={schema}
                                    onChange={(e) => setSchema(e.target.value)}
                                    disabled={isGenerating}
                                    className="min-h-[110px] resize-none rounded-xl border-gray-200 bg-gray-50 font-mono text-[11.5px] leading-relaxed text-gray-600 placeholder:text-gray-300 focus-visible:ring-1 focus-visible:ring-blue-500/30 disabled:opacity-50 dark:border-white/[0.07] dark:bg-white/[0.03] dark:text-white/45 dark:placeholder:text-white/15"
                                />
                            </div>
                            <div className="space-y-2.5 p-4">
                                <label className="flex items-center gap-1.5 font-mono text-[10px] tracking-widest text-gray-400 uppercase dark:text-white/25">
                                    <Lightbulb className="size-3 text-violet-500/70 dark:text-violet-400/70" />
                                    Evidence
                                </label>
                                <Textarea
                                    placeholder={`Optional. Example:\n- total_amount means transaction value\n- active users are users with status = 1`}
                                    value={evidence}
                                    onChange={(e) =>
                                        setEvidence(e.target.value)
                                    }
                                    disabled={isGenerating}
                                    className="min-h-[110px] resize-none rounded-xl border-gray-200 bg-gray-50 font-mono text-[11.5px] leading-relaxed text-gray-600 placeholder:text-gray-300 focus-visible:ring-1 focus-visible:ring-violet-500/30 disabled:opacity-50 dark:border-white/[0.07] dark:bg-white/[0.03] dark:text-white/45 dark:placeholder:text-white/15"
                                />
                            </div>
                        </div>
                    </form>

                    {/* SQL Output */}
                    {(cleanSQL || isGenerating) && (
                        <div className="w-full overflow-hidden rounded-[16px] border border-gray-200 bg-white shadow-sm dark:border-white/10 dark:bg-white/[0.03] dark:shadow-none">
                            <div className="flex items-center justify-between border-b border-gray-100 px-4 py-2.5 dark:border-white/[0.06]">
                                <span className="font-mono text-[10px] tracking-widest text-gray-400 uppercase dark:text-white/25">
                                    Generated SQL
                                </span>
                                {isGenerating && (
                                    <span className="flex items-center gap-1.5 font-mono text-[10px] text-blue-500 dark:text-blue-400">
                                        <span className="size-1.5 animate-pulse rounded-full bg-blue-500 dark:bg-blue-400" />
                                        Generating...
                                    </span>
                                )}
                                {!isGenerating && cleanSQL && (
                                    <button
                                        type="button"
                                        onClick={() => {
                                            navigator.clipboard.writeText(
                                                cleanSQL,
                                            );
                                            toast.success('SQL copied!');
                                        }}
                                        className="font-mono text-[10px] tracking-widest text-gray-400 uppercase transition hover:text-gray-600 dark:text-white/25 dark:hover:text-white/50"
                                    >
                                        Copy
                                    </button>
                                )}
                            </div>
                            <pre className="overflow-x-auto p-4 font-mono text-[12.5px] leading-relaxed break-words whitespace-pre-wrap text-blue-600 dark:text-blue-300">
                                {cleanSQL}
                                {isGenerating && (
                                    <span className="ml-0.5 inline-block h-[14px] w-[2px] animate-pulse rounded-sm bg-violet-500 align-middle dark:bg-violet-400" />
                                )}
                            </pre>
                        </div>
                    )}
                </div>

                <style>{`
                    :root { --grid-line: rgba(0,0,0,0.04); }
                    .dark { --grid-line: rgba(255,255,255,0.022); }
                `}</style>
            </div>
        </>
    );
}
