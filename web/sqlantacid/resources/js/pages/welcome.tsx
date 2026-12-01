import { Head, Link, usePage } from '@inertiajs/react';
import { ArrowRight, PenBox, Sparkles } from 'lucide-react';
import type { User } from '@/types';

type PageProps = {
    auth: {
        user: User | null;
    };
};

export default function Welcome() {
    const { auth } = usePage<PageProps>().props;
    const isAuthenticated = Boolean(auth.user);

    return (
        <>
            <Head title="Welcome" />
            <div className="flex h-full flex-1 flex-col gap-4 overflow-x-auto rounded-xl p-4">
                <div className="grid gap-4 lg:grid-cols-[1.35fr_0.9fr]">
                    <div className="rounded-xl border border-sidebar-border/70 bg-background p-6 shadow-sm dark:border-sidebar-border">
                        <div className="inline-flex items-center gap-2 rounded-full border border-sidebar-border/70 px-3 py-1 text-xs font-medium tracking-[0.2em] text-muted-foreground uppercase">
                            <Sparkles className="size-3.5" />
                            {isAuthenticated ? 'Signed in' : 'Guest mode'}
                        </div>

                        <h1 className="mt-4 text-3xl font-semibold tracking-tight">
                            Welcome to SQL Antacid
                        </h1>
                        <p className="mt-3 text-justify text-sm text-muted-foreground">
                            SQL Antacid turns a plain-language question into a
                            SQL query, then{' '}
                            <b className="font-semibold text-foreground">
                                repairs its own first draft
                            </b>
                            . Paste your{' '}
                            <b className="font-semibold text-foreground">
                                CREATE TABLE
                            </b>{' '}
                            statements and ask your question. A large language
                            model writes an initial query, and three small
                            language models then re-check its schema usage and
                            logic before the final query is produced.
                        </p>

                        <div className="mt-6 flex flex-wrap gap-3">
                            {isAuthenticated ? (
                                <Link
                                    href="/chat"
                                    className="inline-flex items-center gap-2 rounded-full bg-foreground px-4 py-2 text-sm font-medium text-background transition-colors hover:opacity-90"
                                >
                                    Open chat
                                    <ArrowRight className="size-4" />
                                </Link>
                            ) : (
                                <>
                                    <Link
                                        href="/chat"
                                        className="inline-flex items-center gap-2 rounded-full bg-foreground px-4 py-2 text-sm font-medium text-background transition-colors hover:opacity-90"
                                    >
                                        New chat
                                        <PenBox className="size-4" />
                                    </Link>
                                </>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </>
    );
}
