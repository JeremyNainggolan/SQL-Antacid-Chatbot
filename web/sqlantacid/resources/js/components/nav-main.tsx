import { Link, usePage } from '@inertiajs/react';
import {
    SidebarGroup,
    SidebarGroupLabel,
    SidebarMenu,
    SidebarMenuButton,
    SidebarMenuItem,
} from '@/components/ui/sidebar';
import { useCurrentUrl } from '@/hooks/use-current-url';
import type { NavItem } from '@/types';

type HistoryItem = { id: number; question: string };

export function NavMain({ items = [] }: { items: NavItem[] }) {
    const { isCurrentUrl } = useCurrentUrl();
    const { history = [] } = usePage<{ history?: HistoryItem[] }>().props;

    return (
        <SidebarGroup className="px-2 py-0">
            <SidebarMenu>
                {items.map((item) => (
                    <SidebarMenuItem key={item.title}>
                        <SidebarMenuButton
                            asChild
                            isActive={isCurrentUrl(item.href)}
                            tooltip={{ children: item.title }}
                        >
                            <Link href={item.href} prefetch>
                                {item.icon && <item.icon />}
                                <span>{item.title}</span>
                            </Link>
                        </SidebarMenuButton>
                    </SidebarMenuItem>
                ))}
            </SidebarMenu>

            {history.length > 0 && (
                <>
                    <SidebarGroupLabel className="mt-2">
                        Recents
                    </SidebarGroupLabel>
                    <SidebarMenu>
                        {history.map((chat) => {
                            const href = `/chat/${chat.id}`;

                            return (
                                <SidebarMenuItem key={chat.id}>
                                    <SidebarMenuButton
                                        asChild
                                        isActive={isCurrentUrl(href)}
                                        tooltip={{ children: chat.question }}
                                    >
                                        <Link href={href}>
                                            <span className="truncate">
                                                {chat.question}
                                            </span>
                                        </Link>
                                    </SidebarMenuButton>
                                </SidebarMenuItem>
                            );
                        })}
                    </SidebarMenu>
                </>
            )}
        </SidebarGroup>
    );
}
